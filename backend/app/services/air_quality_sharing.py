"""Shareability gate for coarse, non-personal air-quality context."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from backend.app.schemas.api import AirQualityShareability
from backend.app.schemas.air_quality import NormalizedObservation
from backend.app.schemas.common import ProvenanceLabel


_SOURCE_REGISTRY_PATH = Path(__file__).resolve().parents[3] / "data" / "source_registry.json"
_OPEN_METEO_SOURCE_ID = "src_open_meteo_data_license"
_OPEN_METEO_IDENTITY = "Open-Meteo Air Quality API / CAMS Global"


@lru_cache(maxsize=1)
def _source_registry() -> dict:
    """Load static source permissions once; missing registry means no sharing."""
    try:
        payload = json.loads(_SOURCE_REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def air_quality_shareability(observation: NormalizedObservation) -> AirQualityShareability:
    """Permit only live Open-Meteo data covered by the reviewed CC BY source row."""
    if observation.is_archived_fixture:
        return AirQualityShareability(shareable=False, reason="archived_fixture")
    if not observation.is_live:
        return AirQualityShareability(shareable=False, reason="not_live")
    if any(token in observation.data_quality_status.lower() for token in ("stale", "degraded", "invalid")):
        return AirQualityShareability(shareable=False, reason="stale_or_degraded")
    if "PM2.5" not in observation.readings:
        return AirQualityShareability(shareable=False, reason="pm25_unavailable")
    if (observation.provider != "Open-Meteo"
            or observation.source_identity != _OPEN_METEO_IDENTITY
            or observation.provenance != ProvenanceLabel.MODELLED):
        return AirQualityShareability(shareable=False, reason="source_not_approved")

    source_rows = _source_registry().get("sources", [])
    if not isinstance(source_rows, list):
        return AirQualityShareability(shareable=False, reason="source_not_approved")
    source = next((row for row in source_rows if isinstance(row, dict)
                   and row.get("source_id") == _OPEN_METEO_SOURCE_ID
                   and row.get("review_status") == "source-checked"), None)
    if source is None or source.get("url") != "https://open-meteo.com/en/license":
        return AirQualityShareability(shareable=False, reason="source_not_approved")

    return AirQualityShareability(
        shareable=True,
        reason="approved_source_terms",
        source_id=_OPEN_METEO_SOURCE_ID,
        attribution="Data: Open-Meteo Air Quality API / CAMS Global",
        licence_url=source["url"],
    )
