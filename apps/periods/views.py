"""Voting-period public views.

The public site lives mostly under the ``periods`` namespace: homepage,
one page per voting period that lets a visitor cast votes, and a results
page. A period page presents the two-round method first (round 1, then —
once the first-round threshold is met — a second round between the top two
qualifiers), followed by the enabled single-stage methods.
"""

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView
from django.template import loader

from apps.ballots.abuse import (
    COUNTER_HONEYPOT,
    COUNTER_RATE_LIMITED,
    _RATE_LIMITED_MSG,
    bump_counter,
    honeypot_filled,
    is_ballot_limited,
)

from apps.ballots.forms import (
    ApprovalBallotForm,
    IRVBallotForm,
    MajorityJudgmentBallotForm,
    PluralityBallotForm,
    ScoreBallotForm,
    TwoRoundBallotForm,
)
from apps.ballots.models import Ballot, StageCode
from apps.ballots.services import (
    BallotAlreadySubmitted,
    BallotSubmissionsClosed,
    submit_ballot,
)
from apps.ballots.translation import translate
from apps.ballots.validation import BallotValidationError
from apps.participants.services import current_participant, obtain_participant
from apps.periods.methods_content import METHODS, PARTIAL_COMPLETION_ALLOWED, SECTIONS
from apps.periods.models import VotingPeriod
from apps.results.publication import (
    enabled_method_codes,
    method_is_ready_for_publication,
    valid_ballot_count,
)
from apps.results.services import (
    current_two_round_qualifiers,
    refresh_period,
)
from apps.results.models import CalculationRun
from counting.condorcet import condorcet_count


class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["periods"] = VotingPeriod.objects.filter(
            status__in=[
                VotingPeriod.Status.SCHEDULED,
                VotingPeriod.Status.OPEN,
            ]
        ).order_by("starts_at", "slug")
        return context


class MethodDetailView(TemplateView):
    """One voting method: a structured explanation page (A3)."""

    template_name = "periods/method_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        code = self.kwargs["method_code"]
        data = METHODS.get(code)
        if data is None:
            data = METHODS.get("plurality")
            code = "plurality"
        section_items = [
            {
                "title": title,
                "kind": "list" if key in ("advantages", "limits") else "text",
                "items": data[key] if key in ("advantages", "limits") else None,
                "text": data[key] if key not in ("advantages", "limits") else None,
            }
            for key, title in SECTIONS
        ]
        context.update(
            {
                "method_code": code,
                "method": data,
                "section_items": section_items,
                "partial_allowed": code in PARTIAL_COMPLETION_ALLOWED,
                "all_methods": [
                    (c, METHODS[c]["label"]) for c in METHODS
                ],
            }
        )
        return context


class AboutView(TemplateView):
    """À propos : the experiment's purpose, context and participation (A4)."""

    template_name = "info/about.html"



def robots_txt(request):
    """Serve robots.txt (public crawling rules; admin disallowed)."""
    site_url = request.build_absolute_uri("/").rstrip("/")
    template = loader.get_template("robots.txt")
    body = template.render({"site_url": site_url}, request)
    return HttpResponse(body, content_type="text/plain")


class SitemapView(TemplateView):
    """Serve a minimal sitemap.xml naming the key navigable pages."""

    template_name = "sitemap.xml"
    content_type = "application/xml"

    def get_context_data(self, **kwargs):
        from apps.periods.models import VotingPeriod

        context = super().get_context_data(**kwargs)
        base = self.request.build_absolute_uri("/").rstrip("/")
        names = [
            "periods:home",
            "periods:about",
            "periods:methodology",
            "periods:privacy",
        ]
        urls = [base + reverse(name) for name in names]
        urls += [
            base
            + reverse("periods:period_detail", kwargs={"slug": p.slug})
            for p in VotingPeriod.objects.all()
        ]
        context["loc_urls"] = urls
        return context

class MethodologyView(TemplateView):
    """Méthodologie : the detailed educational/methodological reference (A4)."""

    template_name = "info/methodology.html"


class LimitationsView(TemplateView):
    """Limites : methodological limits of a voluntary online sample (A4)."""

    template_name = "info/limitations.html"


class PrivacyView(TemplateView):
    """Confidentialité : separate, practical data-handling page (A4)."""

    template_name = "info/privacy.html"


# Canonical order for the ballot forms and their display labels.
_METHOD_LABELS = {
    "plurality": _("Vote uninominal (un tour)"),
    "approval": _("Vote par approbation"),
    "irv": _("Vote alternatif (second choix)"),
    "score": _("Vote par note"),
    "majority_judgment": _("Jugement majoritaire"),
    "two_round": _("Scrutin à deux tours"),
}

# The single-stage methods that get a public ballot form.
_SINGLE_STAGE_METHODS = (
    "plurality",
    "approval",
    "irv",
    "score",
    "majority_judgment",
)

# A method may carry a staged hidden field naming the method to dispatch on.
_SAFE_METHOD_CODES = frozenset(_SINGLE_STAGE_METHODS)


def _config_for(period, method_code):
    from apps.counting.models import MethodConfiguration
    from apps.counting.validation import normalise_configuration

    obj = MethodConfiguration.objects.filter(
        period=period, method_code=method_code
    ).first()
    return normalise_configuration(method_code, obj.configuration if obj else {})


def _build_ballot_form(method_code, candidates, config, data=None):
    if method_code == "plurality":
        return PluralityBallotForm(data=data, candidates=candidates)
    if method_code == "approval":
        return ApprovalBallotForm(data=data, candidates=candidates)
    if method_code == "irv":
        return IRVBallotForm(data=data, candidates=candidates)
    if method_code == "score":
        return ScoreBallotForm(data=data, candidates=candidates, config=config)
    if method_code == "majority_judgment":
        return MajorityJudgmentBallotForm(
            data=data, candidates=candidates, config=config
        )
    raise ValueError(f"no ballot form for {method_code!r}")


class PeriodDetailView(TemplateView):
    """One voting period: a two-round section followed by the alternative
    single-stage method ballots."""

    template_name = "periods/period_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["period"] = self.get_period()
        return context

    def get_period(self) -> VotingPeriod:
        return get_object_or_404(
            VotingPeriod, slug=self.kwargs["slug"]
        )

    def get_candidates(self):
        return (
            self.get_period()
            .candidates.filter(status="active")
            .order_by("surname_sort_key", "display_name")
        )

    def ballot_methods(self):
        """Enabled single-stage methods, in canonical order."""
        enabled = set(enabled_method_codes(self.get_period()))
        return [code for code in _SINGLE_STAGE_METHODS if code in enabled]

    def two_round_enabled(self) -> bool:
        return "two_round" in enabled_method_codes(self.get_period())

    def _submitted_single(self, period, participant, code) -> bool:
        if participant is None:
            return False
        return Ballot.objects.filter(
            period=period,
            participant=participant,
            method_code=code,
            stage_code=StageCode.SINGLE,
        ).exists()

    def get_ballot_blocks(self, data=None):
        period = self.get_period()
        candidates = list(self.get_candidates())
        participant = current_participant(period, self.request)
        blocks = []
        for code in self.ballot_methods():
            config = _config_for(period, code)
            form = _build_ballot_form(code, candidates, config, data=data)
            blocks.append(
                {
                    "method_code": code,
                    "label": _METHOD_LABELS.get(code, code),
                    "form": form,
                    "submitted": self._submitted_single(period, participant, code),
                }
            )
        return blocks

    # -- shared context -------------------------------------------------
    def _submitted(self, period, participant, stage) -> bool:
        if participant is None:
            return False
        return Ballot.objects.filter(
            period=period,
            participant=participant,
            method_code="two_round",
            stage_code=stage,
        ).exists()

    def _two_round_context(self, data=None):
        """Compute the state needed to render the two-round section."""
        period = self.get_period()
        candidates = list(self.get_candidates())
        participant = current_participant(period, self.request)

        ctx = {
            "enabled": self.two_round_enabled(),
            "round_1_done": self._submitted(period, participant, StageCode.ROUND_1),
            "round_1_form": None,
            "round_2_open": False,
            "round_2_done": False,
            "round_2_form": None,
            "status": None,
            "first_round_winner": None,
            "qualifiers": [],
            "first_round_valid": valid_ballot_count(
                period, "two_round", StageCode.ROUND_1
            ),
            "first_round_threshold": period.first_round_threshold,
        }
        if not ctx["enabled"]:
            return ctx

        # The visitor can still cast (or re-fill) a first-round ballot if the
        # period is open and they have not already done so in this stage.
        if not ctx["round_1_done"]:
            ctx["round_1_form"] = TwoRoundBallotForm(
                data=data, candidates=candidates, method_code="two_round"
            )

        first_valid = ctx["first_round_valid"]
        if first_valid < ctx["first_round_threshold"]:
            ctx["status"] = "round2_waiting"
            return ctx

        qualifiers, first_winner, blocked = current_two_round_qualifiers(period)
        by_id = {str(c.id): c for c in candidates}
        qualifier_candidates = [
            by_id[q] for q in qualifiers if q in by_id
        ]
        ctx["first_round_winner"] = (
            by_id.get(first_winner) if first_winner else None
        )
        ctx["qualifiers"] = qualifier_candidates

        if first_winner is not None:
            ctx["status"] = "elected_round1"
            return ctx
        if blocked or len(qualifier_candidates) != 2:
            ctx["status"] = "round2_blocked"
            return ctx

        ctx["round_2_open"] = True
        ctx["round_2_done"] = self._submitted(
            period, participant, StageCode.ROUND_2
        )
        ctx["status"] = "round2_open"
        if not ctx["round_2_done"]:
            ctx["round_2_form"] = TwoRoundBallotForm(
                data=data, candidates=qualifier_candidates, method_code="two_round"
            )
        return ctx

    def _page_context(self, data=None):
        context = self.get_context_data()
        context["two_round"] = self._two_round_context(data=data)
        context["ballot_blocks"] = self.get_ballot_blocks(data=data)
        context["just_voted"] = "voted" in self.request.GET
        base_url = reverse("periods:period_detail", kwargs={"slug": self.get_period().slug})
        context["encourage_link"] = base_url
        context["notify_form"] = self._notify_form()
        context["demographics_form"] = self._demographics_form()
        return context

    def _notify_form(self):
        """Optional \"notify me when results publish\" form (C3a)."""
        from apps.notifications.forms import NotifyMeForm

        return NotifyMeForm()

    def _demographics_form(self):
        """Optional anonymous demographics form (C3b)."""
        from apps.demographics.forms import DemographicsForm

        return DemographicsForm()

    # -- GET ------------------------------------------------------------
    def get(self, request, *args, **kwargs):
        return self.render_to_response(self._page_context())

    # -- POST -----------------------------------------------------------
    def post(self, request, *args, **kwargs):
        period = self.get_period()

        # Honeypot filled -> silent drop: no ballot, no recount, no message.
        if honeypot_filled(request.POST):
            bump_counter(period, COUNTER_HONEYPOT)
            return self.render_to_response(self._page_context())

        # Rate limit keyed on the session participant (never IP). Called
        # directly (not via the class-decorator form, which binds ``self``).
        limited = is_ballot_limited(request, period)
        if limited:
            bump_counter(period, COUNTER_RATE_LIMITED)
            messages.error(request, _RATE_LIMITED_MSG)
            return self.render_to_response(self._page_context())

        method_code = request.POST.get("method", "")
        if method_code == "two_round":
            return self._post_two_round(request, period)
        if method_code not in _SAFE_METHOD_CODES:
            return self.render_to_response(self._page_context())
        return self._post_single(request, period, method_code)

    def _redirect_ok(self, period):
        return HttpResponseRedirect(self.get_success_url(period))

    def _submit(self, request, period, method_code, stage, payload):
        participant = obtain_participant(period, request)
        return submit_ballot(
            period,
            participant,
            method_code,
            stage,
            payload,
            idempotency_key=self._idempotency_key(request),
        )

    def _post_single(self, request, period, method_code):
        config = _config_for(period, method_code)
        form = _build_ballot_form(
            method_code, list(self.get_candidates()), config, data=request.POST
        )
        if form.is_valid():
            try:
                self._submit(
                    request, period, method_code, "single", form.to_payload()
                )
            except BallotAlreadySubmitted:
                messages.info(request, _("Vous avez déjà voté pour cette méthode."))
            except BallotSubmissionsClosed:
                messages.error(request, _("La période n'accepte plus de votes."))
            except BallotValidationError as exc:
                form.payload_error(exc)
            else:
                messages.success(request, _("Votre vote a bien été enregistré."))
                return self._redirect_ok(period)
        context = self._page_context(data=request.POST)
        for block in context["ballot_blocks"]:
            if block["method_code"] == method_code:
                block["form"] = form
        return self.render_to_response(context)

    def _post_two_round(self, request, period):
        stage = request.POST.get("stage", "")
        if stage == StageCode.ROUND_1:
            form = TwoRoundBallotForm(
                data=request.POST,
                candidates=list(self.get_candidates()),
                method_code="two_round",
            )
        elif stage == StageCode.ROUND_2:
            qualifiers, first_winner, _blocked = current_two_round_qualifiers(period)
            if (
                valid_ballot_count(period, "two_round", StageCode.ROUND_1)
                < period.first_round_threshold
                or first_winner is not None
            ):
                messages.error(request, _("Le second tour n'est pas encore ouvert."))
                return self._redirect_ok(period)
            by_id = {str(c.id): c for c in self.get_candidates()}
            qualifier_candidates = [by_id[q] for q in qualifiers if q in by_id]
            if len(qualifier_candidates) != 2:
                messages.error(request, _("Le second tour n'est pas encore ouvert."))
                return self._redirect_ok(period)
            form = TwoRoundBallotForm(
                data=request.POST,
                candidates=qualifier_candidates,
                method_code="two_round",
            )
        else:
            return self.render_to_response(self._page_context())

        if not form.is_valid():
            context = self._page_context(data=request.POST)
            ctx = context["two_round"]
            if stage == StageCode.ROUND_1 and not ctx["round_1_done"]:
                ctx["round_1_form"] = form
            elif stage == StageCode.ROUND_2 and ctx["round_2_open"] and not ctx["round_2_done"]:
                ctx["round_2_form"] = form
            return self.render_to_response(context)

        try:
            self._submit(request, period, "two_round", stage, form.to_payload())
        except BallotAlreadySubmitted:
            messages.info(request, _("Vous avez déjà voté à ce tour."))
        except BallotSubmissionsClosed:
            messages.error(request, _("La période n'accepte plus de votes."))
        except BallotValidationError as exc:
            form.payload_error(exc)
            context = self._page_context(data=request.POST)
            ctx = context["two_round"]
            if stage == StageCode.ROUND_1 and not ctx["round_1_done"]:
                ctx["round_1_form"] = form
            elif stage == StageCode.ROUND_2 and ctx["round_2_open"] and not ctx["round_2_done"]:
                ctx["round_2_form"] = form
            return self.render_to_response(context)
        else:
            messages.success(request, _("Votre vote a bien été enregistré."))
            return self._redirect_ok(period)

    def _idempotency_key(self, request) -> str | None:
        key = request.POST.get("idempotency_key")
        return key or None

    def get_success_url(self, period):
        return reverse("periods:period_detail", kwargs={"slug": period.slug}) + "?voted=1"


class PeriodResultsView(TemplateView):
    """Count every enabled method for a period and show published results.

    Results below a method's publication threshold are shown as
    ``ready=False`` (not yet publishable). Counting always creates a fresh,
    immutable ``CalculationRun`` (it never overwrites history).
    """

    template_name = "periods/period_results.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        period = get_object_or_404(VotingPeriod, slug=self.kwargs["slug"])
        name_map = {str(pc.id): pc.display_name for pc in period.candidates.all()}

        self._debounce_refresh(period)

        runs = {
            run.method_code: run
            for run in self._current_runs(period)
        }
        results = [
            _summarise_method(period, code, runs[code], name_map, _METHOD_LABELS)
            for code in enabled_method_codes(period)
        ]
        context.update({
            "period": period,
            "results": results,
            "condorcet": _condorcet_summary(period, name_map),
            "cross_method": _cross_method_table(results, name_map, period),
        })
        return context

    def _debounce_refresh(self, period):
        """Refresh results at most once per ``RESULTS_REFRESH_SECONDS``.

        On first read a recount is triggered for every enabled method; an
        unchanged input reuses the latest ``CalculationRun`` so history does
        not grow on every page view. Subsequent views within the debounce
        window serve the cached runs without recounting.
        """
        window = getattr(settings, "RESULTS_REFRESH_SECONDS", 300)
        cache_key = f"results:refresh:{period.slug}"
        if cache.get(cache_key):
            return
        cache.set(cache_key, True, timeout=window)
        refresh_period(period, publish=True)

    def _current_runs(self, period):
        """Latest stored run per enabled method (already refreshed/published)."""
        return [
            CalculationRun.objects.filter(
                period=period, method_code=code
            ).order_by("-created_at").first()
            for code in enabled_method_codes(period)
        ]



class PeriodResultsDownloadView(TemplateView):
    """Serve aggregated, non-identifying results as CSV or JSON (E7).

    Downloads only aggregate, already-published outcomes (winner + candidate
    counts per method). No per-voter response, ballot, or participant data
    is ever included. 404 when nothing has been published yet.
    """

    def get(self, request, *args, **kwargs):
        from django.shortcuts import get_object_or_404 as go404
        from apps.results.public_downloads import download_results

        period = go404(VotingPeriod, slug=self.kwargs["slug"])
        export_format = request.GET.get("format", "csv").lower()
        if export_format not in ("csv", "json"):
            export_format = "csv"
        # Ensure a current published run exists before downloading.
        from apps.results.services import refresh_period
        refresh_period(period, publish=True)
        return download_results(period, export_format)


def _condorcet_summary(period, name_map):
    """Derive a Condorcet analysis from the IRV (ranked) ballots.

    This is a pure analysis over stored preference ballots — Condorcet is
    not a ballot-collecting method, so it is computed live (no stored run).
    """
    translation = translate(period, "irv", StageCode.SINGLE)
    ballots = [list(ballot) for ballot in translation.ballots]
    result = condorcet_count(ballots, candidates=list(translation.candidates))
    matrix = [
        {
            "a": name_map.get(str(p.candidate_a), str(p.candidate_a)),
            "b": name_map.get(str(p.candidate_b), str(p.candidate_b)),
            "a_over_b": p.a_over_b,
            "b_over_a": p.b_over_a,
            "usable": p.usable,
            "pair_winner": (
                name_map.get(str(p.winner_of_pair), str(p.winner_of_pair))
                if p.winner_of_pair
                else None
            ),
        }
        for p in result.matrix
    ]
    return {
        "has_data": result.total_ballots > 0,
        "total_ballots": result.total_ballots,
        "winner": (
            name_map.get(str(result.condorcet_winner), str(result.condorcet_winner))
            if result.condorcet_winner
            else None
        ),
        "has_cycle": result.has_majority_cycle,
        "smith_set": [
            name_map.get(str(c), str(c)) for c in sorted(result.smith_set)
        ],
        "coverage": result.coverage,
        "usable_comparisons": result.usable_comparisons,
        "matrix": matrix,
    }


def _summarise_method(period, method_code, run, name_map, labels):
    outcome = (run.result_payload or {}).get("outcome") or {}
    if method_code == "two_round":
        base = _summarise_two_round(run, outcome, name_map)
    else:
        base = _summarise_single(period, method_code, outcome, name_map)
    base["method_code"] = method_code
    base["label"] = labels.get(method_code, method_code)
    base["ready"] = method_is_ready_for_publication(period, method_code)
    base["published"] = bool(run.is_published)
    base["repro"] = {
        "algorithm_version": run.algorithm_version,
        "configuration_hash": (run.configuration_hash or "")[:12],
        "input_hash": (run.input_hash or "")[:12],
        "cutoff_at": run.input_cutoff_at,
        "run_at": run.created_at,
        "published_at": run.published_at,
    }
    base["cells"] = _cells_for(period, method_code, outcome, name_map)
    base["run"] = run
    return base


def _names(name_map, candidate_ids):
    return [name_map.get(str(i), str(i)) for i in (candidate_ids or [])]


def _summarise_single(period, method_code, outcome, name_map):
    winner_id = outcome.get("winner")
    counts = outcome.get("counts") or []
    max_count = max((c.get("count") or 0) for c in counts) if counts else 0
    base = {
        "two_round": False,
        "winner_name": name_map.get(str(winner_id)) if winner_id else None,
        "valid_ballots": outcome.get("valid_ballots"),
        "blank_ballots": outcome.get("blank_ballots"),
        "total_ballots": outcome.get("total_ballots"),
        "counts": [
            {
                "name": name_map.get(str(c["candidate"])),
                "count": c.get("count"),
                "percentage": c.get("percentage"),
                "bar_width": (
                    round((c.get("count") or 0) / max_count * 100, 1)
                    if max_count
                    else 0
                ),
            }
            for c in counts
        ],
    }
    base["detail"] = _method_detail(period, method_code, outcome, name_map)
    return base


def _bar_rows(raw_rows, name_map):
    """Annotate count rows with a width proportional to the group maximum."""
    rows = [
        {
            "name": name_map.get(str(c["candidate"])),
            "count": c.get("count"),
            "percentage": c.get("percentage"),
        }
        for c in raw_rows
    ]
    max_count = max((r["count"] or 0) for r in rows) if rows else 0
    for row in rows:
        row["bar_width"] = (
            round((row["count"] or 0) / max_count * 100, 1) if max_count else 0
        )
    return rows


def _summarise_two_round(run, outcome, name_map):
    """Extract the two-round fields from a stored two-round payload."""
    first = outcome.get("first_candidates") or []
    second = outcome.get("second_candidates")
    first_winner = outcome.get("first_round_winner")
    winner_id = outcome.get("winner")
    second_winner = outcome.get("second_round_winner")
    return {
        "two_round": True,
        "winner_name": name_map.get(str(winner_id)) if winner_id else None,
        "first_round_winner": (
            name_map.get(str(first_winner)) if first_winner else None
        ),
        "second_round_winner": (
            name_map.get(str(second_winner)) if second_winner else None
        ),
        "qualifiers": _names(
            name_map, outcome.get("second_round_candidates")
        ),
        "qualification_blocked": bool(outcome.get("qualification_blocked")),
        "second_round_tie": bool(outcome.get("second_round_tie")),
        "participation_change": outcome.get("participation_change"),
        "first_total": outcome.get("first_total"),
        "second_total": outcome.get("second_total"),
        "first_candidates": _bar_rows(first, name_map),
        "second_candidates": _bar_rows(second, name_map) if second else None,
    }


def _annotate_widths(rows, count_key="count", width_key="bar_width"):
    """Set a 0–100 bar width on each row proportional to the group maximum."""
    if not rows:
        return rows
    max_val = max((r.get(count_key) or 0) for r in rows)
    for row in rows:
        row[width_key] = (
            round((row.get(count_key) or 0) / max_val * 100, 1) if max_val else 0
        )
    return rows


def _method_detail(period, method_code, outcome, name_map):
    """Per-method detailed sections beyond the shared totals (B3)."""
    if method_code == "irv":
        return _irv_detail(outcome, name_map)
    if method_code == "majority_judgment":
        return _mj_detail(outcome, name_map)
    if method_code == "score":
        return _score_detail(outcome, name_map)
    return {"kind": "counts"}


def _irv_detail(outcome, name_map):
    all_rounds = outcome.get("rounds") or []
    n_rounds = len(all_rounds)
    rounds = []
    for r in all_rounds:
        tally = sorted(
            (
                {"name": name_map.get(str(k), str(k)), "count": v}
                for k, v in (r.get("tally") or {}).items()
            ),
            key=lambda row: -row["count"],
        )
        transfers = []
        for key, count in (r.get("transfers") or {}).items():
            parts = str(key).split("|")
            src = parts[0] if parts else ""
            dst = parts[1] if len(parts) > 1 else ""
            transfers.append({
                "from": name_map.get(str(src), str(src)),
                "to": name_map.get(str(dst), str(dst)),
                "count": count,
            })
        rounds.append({
            "number": r.get("round_number"),
            "active_votes": r.get("active_votes"),
            "threshold": r.get("threshold"),
            "exhausted": r.get("exhausted"),
            "eliminated": [
                name_map.get(str(c), str(c)) for c in (r.get("eliminated") or [])
            ],
            "tally": _annotate_widths(tally),
            "transfers": transfers,
            "is_final": r.get("round_number") == n_rounds,
        })
    return {
        "kind": "irv",
        "rounds": rounds,
        "exhausted_ballots": outcome.get("exhausted_ballots"),
        "terminal_tie": bool(outcome.get("terminal_tie")),
    }


def _mj_detail(outcome, name_map):
    grade_levels = outcome.get("grade_levels") or []
    candidates = []
    for c in outcome.get("candidates") or []:
        tally = list(c.get("tally") or [])
        if grade_levels:
            distribution = [
                {
                    "grade": str(g),
                    "count": tally[i] if i < len(tally) else 0,
                }
                for i, g in enumerate(grade_levels)
            ]
        else:
            distribution = [
                {"grade": str(i), "count": v} for i, v in enumerate(tally)
            ]
        candidates.append({
            "name": name_map.get(str(c.get("candidate")), str(c.get("candidate"))),
            "ungraded": bool(c.get("ungraded")),
            "median_grade": c.get("median_grade_code"),
            "total": c.get("total"),
            "distribution": _annotate_widths(distribution),
        })
    return {
        "kind": "majority_judgment",
        "candidates": candidates,
        "grade_levels": [str(g) for g in grade_levels],
    }


def _score_detail(outcome, name_map):
    candidates = [
        {
            "name": name_map.get(str(c.get("candidate")), str(c.get("candidate"))),
            "average": c.get("average"),
            "n_scores": c.get("n_scores"),
            "total": c.get("total"),
        }
        for c in outcome.get("candidates") or []
    ]
    _annotate_widths(candidates, count_key="n_scores", width_key="bar_width")
    scale_max = outcome.get("scale_max")
    for cand in candidates:
        avg = cand.get("average")
        cand["avg_bar_width"] = (
            round(avg / scale_max * 100, 1)
            if (scale_max and avg is not None)
            else 0
        )
    return {
        "kind": "score",
        "candidates": candidates,
        "scale_min": outcome.get("scale_min"),
        "scale_max": scale_max,
    }


def _irv_ranks(outcome):
    """Final placement per candidate for IRV (winner = 1)."""
    winner = outcome.get("winner")
    eliminated = [
        str(c)
        for r in (outcome.get("rounds") or [])
        for c in (r.get("eliminated") or [])
    ]
    rank = {}
    if winner is not None:
        rank[str(winner)] = 1
    place = 2
    # Last eliminated placed best among the losers.
    for cid in reversed(eliminated):
        if cid not in rank:
            rank[cid] = place
            place += 1
    return rank


def _cells_for(period, method_code, outcome, name_map):
    """Per-candidate comparable cells for the cross-method table."""
    ids = [str(pc.id) for pc in period.candidates.all()]
    empty = {"value": None, "text": "—", "winner": False}
    winner_id = str(outcome["winner"]) if outcome.get("winner") else None
    cells = {}

    if method_code in ("plurality", "approval"):
        for c in outcome.get("counts") or []:
            cid = str(c.get("candidate"))
            pct = c.get("percentage")
            cells[cid] = {
                "value": pct if pct is not None else c.get("count"),
                "text": f"{pct:.1f}%" if pct is not None else str(c.get("count", 0)),
                "winner": cid == winner_id,
            }
    elif method_code == "score":
        for c in outcome.get("candidates") or []:
            cid = str(c.get("candidate"))
            avg = c.get("average")
            cells[cid] = {
                "value": avg,
                "text": f"{avg:.2f}" if avg is not None else "—",
                "winner": cid == winner_id,
            }
    elif method_code == "majority_judgment":
        for c in outcome.get("candidates") or []:
            cid = str(c.get("candidate"))
            cells[cid] = {
                "value": c.get("median_index"),
                "text": c.get("median_grade_code") if not c.get("ungraded") else "—",
                "winner": cid == winner_id,
            }
    elif method_code == "irv":
        for cid, rank in _irv_ranks(outcome).items():
            cells[cid] = {
                "value": rank,
                "text": {1: "1", 2: "2", 3: "3"}.get(rank, str(rank)),
                "winner": cid == winner_id,
            }
    elif method_code == "two_round":
        first_winner = (
            str(outcome["first_round_winner"]) if outcome.get("first_round_winner") else None
        )
        second_round = {str(c) for c in (outcome.get("second_round_candidates") or [])}
        has_second = bool(outcome.get("second_round_candidates"))
        for cid in ids:
            if cid == winner_id:
                text = "Élu(e)"
            elif first_winner and cid == first_winner and not has_second:
                text = "Élu(e)"
            elif cid in second_round:
                text = "2e tour"
            else:
                text = "—"
            cells[cid] = {"value": None, "text": text, "winner": cid == winner_id}

    return {cid: cells.get(cid, empty) for cid in ids}


def _cross_method_table(results, name_map, period):
    """Candidate-centred comparison table across all enabled methods."""
    ids = [str(pc.id) for pc in period.candidates.all()]
    return {
        "methods": results,
        "rows": [
            {
                "name": name_map.get(cid, cid),
                "cells": [
                    r["cells"].get(cid) or {"text": "—", "value": None, "winner": False}
                    for r in results
                ],
            }
            for cid in ids
        ],
    }
