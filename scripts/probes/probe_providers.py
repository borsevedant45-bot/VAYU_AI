"""
VAYU Phase 01: Provider Probe Script
Tests accessibility, schemas, rate limits, and latency for:
1. Open-Meteo Air Quality API
2. OpenAQ API (v3 / v2)
3. CPCB / Central Control Room public endpoints
4. CAQM / DPCC portals
"""

import json
import ssl
import sys
import time
import urllib.error
import urllib.request

# Delhi test coordinates (Connaught Place / Central Delhi, and Anand Vihar)
DELHI_CENTRAL = {"lat": 28.63, "lon": 77.20, "name": "Connaught Place / Central Delhi"}
DELHI_ANAND_VIHAR = {"lat": 28.65, "lon": 77.31, "name": "Anand Vihar"}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "VAYU-DataAuditor/1.0 (Hackathon Verification; contact: research@vayu.local)"
}


def test_url(name, url, headers=None, timeout=10):
    req_headers = dict(HEADERS)
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    start_time = time.time()
    result = {
        "provider": name,
        "url": url,
        "status": None,
        "latency_ms": None,
        "error": None,
        "data_preview": None,
        "headers": {},
    }
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=timeout) as response:
            latency = int((time.time() - start_time) * 1000)
            result["status"] = response.status
            result["latency_ms"] = latency
            resp_headers = dict(response.headers)
            result["headers"] = {
                k: resp_headers[k]
                for k in ["content-type", "date", "x-ratelimit-remaining", "server"]
                if k in resp_headers
            }
            body = response.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(body)
                result["data_preview"] = parsed
            except Exception:
                result["data_preview"] = body[:500]
    except urllib.error.HTTPError as e:
        result["status"] = e.code
        result["latency_ms"] = int((time.time() - start_time) * 1000)
        result["error"] = f"HTTPError: {e.code} {e.reason}"
        try:
            err_body = e.read().decode("utf-8", errors="replace")
            result["data_preview"] = json.loads(err_body)
        except Exception:
            pass
    except Exception as e:
        result["latency_ms"] = int((time.time() - start_time) * 1000)
        result["error"] = f"{type(e).__name__}: {str(e)}"
    return result


def main():
    probes = [
        # 1. Open-Meteo Air Quality (Global CAMS & default models)
        (
            "Open-Meteo Default (PM2.5, PM10, AQI, CO, NO2, O3, SO2)",
            f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={DELHI_CENTRAL['lat']}&longitude={DELHI_CENTRAL['lon']}&hourly=pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide,european_aqi,us_aqi&timezone=Asia%2FKolkata&forecast_days=3",
            None,
        ),
        (
            "Open-Meteo CAMS Global Domain",
            f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={DELHI_CENTRAL['lat']}&longitude={DELHI_CENTRAL['lon']}&hourly=pm2_5&domains=cams_global&timezone=Asia%2FKolkata&forecast_days=3",
            None,
        ),
        (
            "Open-Meteo Current Conditions",
            f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={DELHI_CENTRAL['lat']}&longitude={DELHI_CENTRAL['lon']}&current=european_aqi,us_aqi,pm2_5,pm10&timezone=Asia%2FKolkata",
            None,
        ),
        # 2. OpenAQ v3
        (
            "OpenAQ v3 Locations (Delhi)",
            "https://api.openaq.org/v3/locations?bbox=76.84,28.40,77.35,28.88&limit=5",
            None,
        ),
        (
            "OpenAQ v2 (Legacy endpoint check)",
            "https://api.openaq.org/v2/locations?city=Delhi&limit=5",
            None,
        ),
        # 3. CPCB & data.gov.in
        (
            "data.gov.in Real-Time AQI API (Sample probe without key)",
            "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69?api-key=test&format=json&limit=5",
            None,
        ),
        (
            "CPCB CCR Portal (Main page accessibility)",
            "https://airquality.cpcb.gov.in/AQI_India/",
            None,
        ),
        (
            "CPCB AQI Portal (Alternate gateway)",
            "https://app.cpcbccr.com/caaqms/",
            None,
        ),
        # 4. CAQM Policy Portal
        (
            "CAQM Delhi Portal",
            "https://caqm.delhi.gov.in",
            None,
        ),
        # 5. DPCC Portal
        (
            "DPCC Official Portal",
            "https://dpcc.delhigovt.nic.in",
            None,
        ),
    ]

    results = []
    print(f"Running {len(probes)} provider probe checks...")
    for name, url, headers in probes:
        print(f"Testing: {name} ...", end=" ", flush=True)
        res = test_url(name, url, headers)
        print(f"Status: {res['status']} | Latency: {res['latency_ms']}ms")
        results.append(res)

    with open("docs/probe_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\nProbe results saved to docs/probe_results.json")


if __name__ == "__main__":
    main()
