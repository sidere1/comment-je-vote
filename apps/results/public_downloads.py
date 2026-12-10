"""Public aggregated downloads (Phase E7).

Exports a voting period's *published* results as an aggregated CSV or JSON
document: one winner and candidate counts per enabled method. This is the
same reproducible aggregate the results page renders — it NEVER includes
per-voter response detail, participant identifiers, ballots, or any other
identifying data.

Reuses the CSV/JSON response helpers from the admin-only export module so
the serialisation format stays consistent across the two surfaces.
"""

from __future__ import annotations

from django.http import Http404, HttpResponse

from apps.results.admin_export import csv_response, json_response
from apps.results.publication import enabled_method_codes
from apps.results.models import CalculationRun

METHOD_LABELS = {
    "plurality": "Pluralité",
    "approval": "Approbation",
    "irv": "Vote alternatif",
    "score": "Score",
    "majority_judgment": "Jugement majoritaire",
    "two_round": "Deux tours",
}


def _latest_runs(period):
    """The most recent stored CalculationRun per enabled method."""
    runs = {}
    for code in enabled_method_codes(period):
        run = (
            CalculationRun.objects.filter(period=period, method_code=code)
            .order_by("-created_at")
            .first()
        )
        if run is not None:
            runs[code] = run
    return runs


def _name_map(period):
    return {str(pc.id): pc.display_name for pc in period.candidates.all()}


def _aggregated(period):
    """Build a public, non-identifying summary of every method's outcome."""
    name_map = _name_map(period)
    runs = _latest_runs(period)
    out = []
    for code in enabled_method_codes(period):
        run = runs.get(code)
        outcome = (run.result_payload or {}).get("outcome") or {} if run else {}
        method = {
            "period_slug": period.slug,
            "period_title": period.title,
            "method_code": code,
            "method_label": METHOD_LABELS.get(code, code),
            "published": bool(run.is_published) if run else False,
            "winner": name_map.get(str(outcome.get("winner"))),
        }
        counts = outcome.get("counts")
        if counts:
            method["counts"] = [
                {
                    "candidate": name_map.get(str(c["candidate"]), str(c["candidate"])),
                    "count": c.get("count"),
                    "percentage": c.get("percentage"),
                }
                for c in counts
            ]
        elif outcome.get("candidates"):  # score / majority_judgment
            method["counts"] = [
                {
                    "candidate": name_map.get(str(c["candidate"]), str(c["candidate"])),
                    "count": c.get("total"),
                    "percentage": None,
                }
                for c in outcome["candidates"]
            ]
        if code == "two_round":
            method["first_round_winner"] = name_map.get(str(outcome.get("first_round_winner")))
            method["second_round_winner"] = name_map.get(str(outcome.get("second_round_winner")))
        out.append(method)
    return out


def download_results(period, export_format: str) -> HttpResponse:
    """Return aggregated results for ``period`` as CSV or JSON.

    ``export_format`` is ``"csv"`` or ``"json"``. 404 when the period has no
    published runs (nothing aggregate to download yet).
    """
    data = _aggregated(period)
    if not any(item["published"] for item in data):
        raise Http404("No published results to download.")

    prefix = f"results-{period.slug}"
    if export_format == "json":
        return json_response(data, f"{prefix}.json")

    # Flatten one row per candidate per method for a CSV table.
    headers = [
        "period_slug", "period_title", "method_code", "method_label",
        "published", "candidate", "count", "percentage",
    ]
    rows = []
    for item in data:
        for row in (item.get("counts") or []):
            rows.append({
                "period_slug": item["period_slug"],
                "period_title": item["period_title"],
                "method_code": item["method_code"],
                "method_label": item["method_label"],
                "published": item["published"],
                "candidate": row["candidate"],
                "count": row["count"],
                "percentage": row["percentage"],
            })
    if not rows:
        raise Http404("No published results to download.")
    return csv_response(rows, headers, f"{prefix}.csv")
