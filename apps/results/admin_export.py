"""Admin-only export helpers (Phase B2).

Admin actions — reachable only from the Django admin — that serialise
ballots and calculation runs into CSV and JSON documents. These exports are
never exposed on the public site; the public site renders results through
the reproducible results page instead.
"""

from __future__ import annotations

import csv
import io
import json

from django.http import HttpResponse


def _filename(prefix: str, export_format: str) -> str:
    return f"{prefix}.{export_format}"


def csv_response(rows, headers, filename) -> HttpResponse:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=headers, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    response = HttpResponse(buffer.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def json_response(data, filename) -> HttpResponse:
    body = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    response = HttpResponse(body, content_type="application/json; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def export_ballots_csv(modeladmin, request, queryset) -> HttpResponse:
    rows = []
    headers = [
        "period",
        "participant",
        "method_code",
        "stage_code",
        "is_blank",
        "submitted_at",
        "candidate",
        "selected",
        "approved",
        "rank",
        "score",
        "grade_code",
    ]
    for ballot in queryset.prefetch_related("entries__period_candidate").iterator(chunk_size=500):
        for entry in ballot.entries.all():
            rows.append({
                "period": ballot.period.slug,
                "participant": str(ballot.participant_id),
                "method_code": ballot.method_code,
                "stage_code": ballot.stage_code,
                "is_blank": ballot.is_blank,
                "submitted_at": ballot.submitted_at,
                "candidate": entry.period_candidate.display_name,
                "selected": entry.selected,
                "approved": entry.approved,
                "rank": entry.rank,
                "score": entry.score,
                "grade_code": entry.grade_code,
            })
    return csv_response(rows, headers, _filename("ballots", "csv"))


def export_ballots_json(modeladmin, request, queryset) -> HttpResponse:
    payload = []
    for ballot in queryset.prefetch_related("entries__period_candidate").iterator(chunk_size=500):
        payload.append({
            "period": ballot.period.slug,
            "participant": str(ballot.participant_id),
            "method_code": ballot.method_code,
            "stage_code": ballot.stage_code,
            "is_blank": ballot.is_blank,
            "submitted_at": ballot.submitted_at,
            "entries": [
                {
                    "candidate": entry.period_candidate.display_name,
                    "selected": entry.selected,
                    "approved": entry.approved,
                    "rank": entry.rank,
                    "score": entry.score,
                    "grade_code": entry.grade_code,
                }
                for entry in ballot.entries.all()
            ],
        })
    return json_response(payload, _filename("ballots", "json"))


def export_runs_csv(modeladmin, request, queryset) -> HttpResponse:
    headers = [
        "period",
        "method_code",
        "algorithm_version",
        "configuration_hash",
        "input_hash",
        "input_cutoff_at",
        "created_at",
        "is_published",
        "published_at",
    ]
    rows = [
        {
            "period": run.period.slug,
            "method_code": run.method_code,
            "algorithm_version": run.algorithm_version,
            "configuration_hash": run.configuration_hash,
            "input_hash": run.input_hash,
            "input_cutoff_at": run.input_cutoff_at,
            "created_at": run.created_at,
            "is_published": run.is_published,
            "published_at": run.published_at,
        }
        for run in queryset.select_related("period").iterator()
    ]
    return csv_response(rows, headers, _filename("results", "csv"))


def export_runs_json(modeladmin, request, queryset) -> HttpResponse:
    payload = [
        {
            "period": run.period.slug,
            "method_code": run.method_code,
            "algorithm_version": run.algorithm_version,
            "configuration_hash": run.configuration_hash,
            "input_hash": run.input_hash,
            "input_cutoff_at": run.input_cutoff_at,
            "created_at": run.created_at,
            "is_published": run.is_published,
            "published_at": run.published_at,
            "result": run.result_payload,
        }
        for run in queryset.select_related("period").iterator()
    ]
    return json_response(payload, _filename("results", "json"))


export_ballots_csv.short_description = "⚠ Exporter les bulletins sélectionnés (CSV)"
export_ballots_json.short_description = "⚠ Exporter les bulletins sélectionnés (JSON)"
export_runs_csv.short_description = "⚠ Exporter les résultats sélectionnés (CSV)"
export_runs_json.short_description = "⚠ Exporter les résultats sélectionnés (JSON)"
