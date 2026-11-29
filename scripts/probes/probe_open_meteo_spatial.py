"""Capture the five-locality Open-Meteo CAMS grid uniqueness check.

The probe is read-only, sends no credentials or household data, and writes a
compact reproducibility artifact. It records every requested locality so the
"five requests, two unique series" finding no longer depends on a truncated
provider response preview.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = ROOT / "docs" / "data-readiness" / "open-meteo-spatial-grid.json"

USER_AGENT = "VAYU-DataReadiness-Probe/1.0 (read-only; non-commercial research)"
TIMEOUT = httpx.Timeout(12.0, connect=6.0)
REQUESTED_LOCALITIES: tuple[tuple[str, float, float], ...] = (
    ("central_delhi", 28.63, 77.20),
    ("east_delhi", 28.65, 77.31),
    ("south_delhi", 28.56, 77.18),
    ("west_delhi", 28.67, 77.12),
    ("north_delhi", 28.73, 77.17),
)
LATITUDES = ",".join(str(lat) for _, lat, _ in REQUESTED_LOCALITIES)
LONGITUDES = ",".join(str(lon) for _, _, lon in REQUESTED_LOCALITIES)
URL = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
    f"?latitude={LATITUDES}&longitude={LONGITUDES}"
    "&hourly=pm2_5&timezone=Asia%2FKolkata&forecast_days=1&domains=cams_global"
)


def _fingerprint(values: list[float | None]) -> str:
    encoded = json.dumps(values, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def _summarize_location(
    locality: str, item: dict[str, Any], requested_latitude: float, requested_longitude: float
) -> dict[str, Any]:
    hourly = item.get("hourly") or {}
    times = hourly.get("time") or []
    values = hourly.get("pm2_5") or []
    if not isinstance(values, list):
        values = []
    finite_values = [value for value in values if isinstance(value, (int, float))]
    return {
        "locality_id": locality,
        "requested_latitude": requested_latitude,
        "requested_longitude": requested_longitude,
        "response_latitude": item.get("latitude"),
        "response_longitude": item.get("longitude"),
        "location_id": item.get("location_id"),
        "elevation_m": item.get("elevation"),
        "interval_count": len(times),
        "first_interval": times[0] if times else None,
        "last_interval": times[-1] if times else None,
        "pm2_5_non_null_count": len(finite_values),
        "pm2_5_min": min(finite_values) if finite_values else None,
        "pm2_5_max": max(finite_values) if finite_values else None,
        "pm2_5_sample": finite_values[:6],
        "series_fingerprint": _fingerprint(values),
    }


def main() -> None:
    started = time.perf_counter()
    requested_at = datetime.now(timezone.utc).isoformat()
    response = httpx.get(
        URL,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=TIMEOUT,
        follow_redirects=True,
    )
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, list) or len(body) != len(REQUESTED_LOCALITIES):
        raise ValueError(
            f"Expected {len(REQUESTED_LOCALITIES)} location objects, received "
            f"{type(body).__name__} with {len(body) if isinstance(body, list) else 'unknown'} entries"
        )

    localities = [
        _summarize_location(locality, item, lat, lon)
        for (locality, lat, lon), item in zip(REQUESTED_LOCALITIES, body, strict=True)
    ]
    groups: dict[str, list[str]] = {}
    for locality in localities:
        groups.setdefault(locality["series_fingerprint"], []).append(locality["locality_id"])

    payload = {
        "schema": "vayu-open-meteo-spatial-grid-v1",
        "requested_at_utc": requested_at,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "url": URL,
        "final_url_host": urlparse(str(response.url)).netloc,
        "http_status": response.status_code,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "credentials_sent": False,
        "provider": "Open-Meteo / CAMS Global",
        "provenance": "Modelled",
        "requested_locality_count": len(REQUESTED_LOCALITIES),
        "unique_series_count": len(groups),
        "unique_series": [
            {"fingerprint": fingerprint, "locality_ids": locality_ids}
            for fingerprint, locality_ids in groups.items()
        ],
        "localities": localities,
        "notes": [
            "Read-only, unauthenticated probe. No API keys or household data were sent.",
            "Response coordinates are model grid-cell centers, not monitoring stations.",
            "Identical fingerprints mean identical PM2.5 series; they do not establish measurement accuracy.",
        ],
    }
    OUTPUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    print(
        f"status={payload['http_status']} localities={payload['requested_locality_count']} "
        f"unique_series={payload['unique_series_count']} latency_ms={payload['latency_ms']}"
    )
    print(f"Wrote {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
