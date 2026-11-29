"""Bounded, read-only provider probes for the Prompt 11C data-readiness review.

This script does not read credentials, does not send household data and does not
modify application state. It records current HTTP status and payload metadata so
availability claims in the readiness package are reproducible.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = ROOT / "docs" / "data-readiness" / "provider-probe-results.json"

USER_AGENT = "VAYU-DataReadiness-Probe/1.0 (read-only; non-commercial research)"
TIMEOUT = httpx.Timeout(12.0, connect=6.0)

OPEN_METEO_CENTRAL = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
    "?latitude=28.63&longitude=77.20"
    "&current=pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide"
    "&hourly=pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide"
    "&timezone=Asia%2FKolkata&forecast_days=2&past_days=1&domains=cams_global"
)

OPEN_METEO_MULTI = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
    "?latitude=28.63,28.65,28.56,28.67,28.73&longitude=77.20,77.31,77.18,77.12,77.17"
    "&hourly=pm2_5&timezone=Asia%2FKolkata&forecast_days=1&domains=cams_global"
)

OPEN_METEO_ARCHIVE = (
    "https://air-quality-api.open-meteo.com/v1/air-quality"
    "?latitude=28.63&longitude=77.20&hourly=pm2_5,pm10"
    "&timezone=Asia%2FKolkata&start_date=2026-11-01&end_date=2026-11-24"
    "&domains=cams_global"
)

PROBES: list[dict[str, Any]] = [
    {
        "probe_id": "open_meteo_forecast_current",
        "target": "Open-Meteo Air Quality forecast and current context",
        "provider": "Open-Meteo / CAMS Global",
        "url": OPEN_METEO_CENTRAL,
        "expect_json": True,
        "provenance_expected": "Modelled current; Forecast future",
    },
    {
        "probe_id": "open_meteo_spatial_grid",
        "target": "Open-Meteo five-locality CAMS grid comparison",
        "provider": "Open-Meteo / CAMS Global",
        "url": OPEN_METEO_MULTI,
        "expect_json": True,
        "provenance_expected": "Modelled",
    },
    {
        "probe_id": "open_meteo_historical",
        "target": "Open-Meteo historical PM2.5 and PM10 availability",
        "provider": "Open-Meteo / CAMS Global",
        "url": OPEN_METEO_ARCHIVE,
        "expect_json": True,
        "provenance_expected": "Historical model/reanalysis, not station observation",
    },
    {
        "probe_id": "data_gov_in_no_key",
        "target": "data.gov.in CPCB CAAQMS resource without API key",
        "provider": "data.gov.in / CPCB",
        "url": (
            "https://api.data.gov.in/resource/"
            "3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69?format=json&limit=5"
        ),
        "expect_json": True,
        "provenance_expected": "Observed station data if authenticated",
    },
    {
        "probe_id": "openaq_v3_no_key",
        "target": "OpenAQ v3 locations without X-API-Key",
        "provider": "OpenAQ",
        "url": "https://api.openaq.org/v3/locations?bbox=76.84,28.40,77.35,28.88&limit=5",
        "expect_json": True,
        "provenance_expected": "Station observation if authenticated and mapped",
    },
    {
        "probe_id": "openaq_v2_legacy",
        "target": "OpenAQ v2 legacy endpoint",
        "provider": "OpenAQ",
        "url": "https://api.openaq.org/v2/locations?city=Delhi&limit=5",
        "expect_json": True,
        "provenance_expected": "Retired",
    },
    {
        "probe_id": "cpcb_ccr_portal",
        "target": "CPCB CCR public AQI portal",
        "provider": "CPCB",
        "url": "https://airquality.cpcb.gov.in/AQI_India/",
        "expect_json": False,
        "provenance_expected": "Observed station data behind portal/session",
    },
    {
        "probe_id": "cpcb_internal_query",
        "target": "CPCB CCR internal query path (GET only)",
        "provider": "CPCB / MapmyIndia",
        "url": "https://airquality.cpcb.gov.in/projectworkflow/client/custom/query/",
        "expect_json": True,
        "provenance_expected": "Session-gated internal API",
    },
    {
        "probe_id": "caqm_home",
        "target": "CAQM official portal",
        "provider": "CAQM",
        "url": "https://caqm.nic.in/",
        "expect_json": False,
        "provenance_expected": "Official policy/order documents",
    },
    {
        "probe_id": "dpcc_home",
        "target": "DPCC official portal",
        "provider": "DPCC",
        "url": "https://dpcc.delhi.gov.in/",
        "expect_json": False,
        "provenance_expected": "Official Delhi policy notices",
    },
]


def _json_preview(body: Any) -> Any:
    if not isinstance(body, (dict, list)):
        return None
    preview = json.dumps(body, ensure_ascii=True)
    return body if len(preview) <= 2500 else preview[:2500] + "...[truncated]"


def _html_summary(text: str) -> dict[str, Any]:
    lowered = text.lower()
    links = []
    for marker in ("grap", "air quality", "aqi", "order", "notification"):
        start = 0
        while len(links) < 12:
            index = lowered.find(marker, start)
            if index < 0:
                break
            snippet = text[max(0, index - 120) : index + 180]
            if "<a" in snippet.lower():
                links.append(snippet.replace("\n", " ")[:260])
            start = index + len(marker)
    return {
        "title_present": "<title" in lowered,
        "grap_mentions": lowered.count("grap"),
        "aqi_mentions": lowered.count("aqi"),
        "link_fragments": links[:8],
    }


def run_probe(spec: dict[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    record: dict[str, Any] = {
        "probe_id": spec["probe_id"],
        "target": spec["target"],
        "provider": spec["provider"],
        "requested_at_utc": datetime.now(timezone.utc).isoformat(),
        "url": spec["url"],
        "http_method": "GET",
        "credentials_sent": False,
        "provenance_expected": spec["provenance_expected"],
    }
    try:
        response = httpx.get(
            spec["url"],
            headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/html;q=0.9,*/*;q=0.8"},
            timeout=TIMEOUT,
            follow_redirects=True,
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        record.update(
            {
                "http_status": response.status_code,
                "latency_ms": elapsed_ms,
                "content_type": response.headers.get("content-type"),
                "final_url_host": urlparse(str(response.url)).netloc,
                "response_bytes": len(response.content),
            }
        )
        text = response.text
        if spec["expect_json"]:
            try:
                body = response.json()
            except ValueError:
                body = None
                record["json_error"] = "response was not valid JSON"
            if isinstance(body, dict):
                if "error" in body:
                    record["error_payload"] = body.get("error")
                if "reason" in body:
                    record["reason"] = body.get("reason")
                if "hourly" in body and isinstance(body["hourly"], dict):
                    hourly = body["hourly"]
                    times = hourly.get("time") or []
                    record["hourly"] = {
                        "interval_count": len(times),
                        "first": times[0] if times else None,
                        "last": times[-1] if times else None,
                        "variables": [key for key in hourly if key != "time"],
                        "units": body.get("hourly_units"),
                        "pm2_5": {
                            "present": "pm2_5" in hourly,
                            "non_null_count": sum(value is not None for value in hourly.get("pm2_5") or []),
                            "min": min((v for v in hourly.get("pm2_5") or [] if v is not None), default=None),
                            "max": max((v for v in hourly.get("pm2_5") or [] if v is not None), default=None),
                        },
                    }
                if "current" in body:
                    record["current"] = body.get("current")
                    record["current_units"] = body.get("current_units")
                if "results" in body and isinstance(body["results"], list):
                    record["result_count"] = len(body["results"])
                    record["results_preview"] = body["results"][:2]
                if "meta" in body:
                    record["meta"] = body.get("meta")
                record["top_level_keys"] = sorted(body.keys())[:20]
            elif isinstance(body, list):
                record["result_count"] = len(body)
                record["results_preview"] = body[:2]
            record["body_preview"] = _json_preview(body)
        else:
            record["html"] = _html_summary(text)
            record["body_preview"] = text[:600].replace("\n", " ")
    except httpx.HTTPError as exc:
        record.update(
            {
                "http_status": None,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "transport_error": type(exc).__name__,
                "transport_error_detail": str(exc)[:300],
            }
        )
    return record


def main() -> None:
    results = [run_probe(spec) for spec in PROBES]
    payload = {
        "schema": "vayu-provider-probe-results-v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "notes": [
            "Read-only, unauthenticated probes. No API keys or household data were sent.",
            "A successful HTTP response does not by itself establish data suitability or station-level accuracy.",
            "Model-derived Open-Meteo values are not monitoring-station observations.",
        ],
        "results": results,
    }
    OUTPUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    for item in results:
        print(
            f"{item['probe_id']}: status={item.get('http_status')} "
            f"latency_ms={item.get('latency_ms')} error={item.get('transport_error') or item.get('json_error')}"
        )
    print(f"Wrote {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
