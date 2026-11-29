"""Resolve displayable Action Library entries against the source registry."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from backend.app.schemas.api import (
    ActionEvidenceReference,
    IndoorActionLibraryItem,
    IndoorActionLibraryResponse,
)


_ROOT = Path(__file__).resolve().parents[3]
_ACTION_LIBRARY_PATH = _ROOT / "data" / "action_library.json"
_SOURCE_REGISTRY_PATH = _ROOT / "data" / "source_registry.json"


def _read_object(path: Path) -> dict[str, Any]:
    """Read a registry object and reject malformed root payloads."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Action Library registry is unavailable or malformed.") from exc
    if not isinstance(payload, dict):
        raise ValueError("Action Library registry must be an object.")
    return payload


def get_reviewed_indoor_actions(
    *, action_library_path: Path = _ACTION_LIBRARY_PATH,
    source_registry_path: Path = _SOURCE_REGISTRY_PATH,
    as_of: date | None = None,
) -> IndoorActionLibraryResponse:
    """Return indoor entries whose review and every evidence reference remain valid.

    AQI triggers and household preconditions are preserved for the UI. The service
    marks applicability as unassessed because no current-AQI/indoor scenario API
    is available to decide whether a library action applies to a household.
    """
    action_data = _read_object(action_library_path)
    source_data = _read_object(source_registry_path)
    action_rows = action_data.get("actions")
    source_rows = source_data.get("sources")
    if not isinstance(action_rows, list) or not isinstance(source_rows, list):
        raise ValueError("Action Library or source registry has an invalid structure.")

    today = as_of or date.today()
    sources = {
        row["source_id"]: row
        for row in source_rows
        if isinstance(row, dict)
        and isinstance(row.get("source_id"), str)
        and row.get("review_status") == "source-checked"
    }

    eligible: list[IndoorActionLibraryItem] = []
    for row in action_rows:
        if not isinstance(row, dict) or row.get("category") != "indoor":
            continue
        if row.get("review_status") != "source-checked":
            continue
        review_date = row.get("review_date")
        evidence_ids = row.get("evidence_ids")
        if not isinstance(review_date, str) or not isinstance(evidence_ids, list) or not evidence_ids:
            continue
        try:
            if date.fromisoformat(review_date) > today:
                continue
        except ValueError:
            continue

        evidence: list[ActionEvidenceReference] = []
        for evidence_id in evidence_ids:
            source = sources.get(evidence_id) if isinstance(evidence_id, str) else None
            if source is None or not all(
                isinstance(source.get(field), str) and source[field].strip()
                for field in ("title", "publisher", "url", "licence_terms")
            ):
                evidence = []
                break
            expires_on = source.get("expires_on")
            if expires_on:
                try:
                    if date.fromisoformat(expires_on) < today:
                        evidence = []
                        break
                except (TypeError, ValueError):
                    evidence = []
                    break
            evidence.append(ActionEvidenceReference(
                source_id=evidence_id,
                title=source["title"],
                publisher=source["publisher"],
                url=source["url"],
                licence_terms=source["licence_terms"],
                review_status="source-checked",
            ))
        if not evidence:
            continue

        try:
            eligible.append(IndoorActionLibraryItem(
                action_id=row["id"],
                category="indoor",
                trigger=row["trigger"],
                preconditions=row["preconditions"],
                exclusions=row["exclusions"],
                safety_flags=row["safety_flags"],
                evidence=evidence,
                english_text=row["english_text"],
                hindi_text=row["hindi_text"],
                review_status="source-checked",
                review_date=review_date,
                current_applicability="not_assessed",
            ))
        except (KeyError, TypeError, ValueError):
            # Invalid rows are withheld; the API never emits partial or untyped data.
            continue

    return IndoorActionLibraryResponse(
        library_version=str(action_data.get("library_version", "")),
        actions=eligible,
    )
