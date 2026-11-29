"""
VAYU Phase 01: In-depth probe for CAQM, CPCB, and Delhi stations
"""

import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
}


def fetch(url, headers=None, post_data=None):
    h = dict(HEADERS)
    if headers:
        h.update(headers)
    data = post_data.encode("utf-8") if isinstance(post_data, str) else post_data
    req = urllib.request.Request(url, headers=h, data=data)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=12) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {
                "status": resp.status,
                "headers": dict(resp.headers),
                "body": body,
            }
    except urllib.error.HTTPError as e:
        return {"status": e.code, "headers": dict(e.headers), "error": str(e)}
    except Exception as e:
        return {"status": None, "error": f"{type(e).__name__}: {str(e)}"}


def probe_caqm():
    print("Testing CAQM at https://caqm.nic.in ...")
    res = fetch("https://caqm.nic.in/")
    print(f"CAQM status: {res.get('status')}")
    if res.get("status") == 200:
        body = res.get("body", "")
        print(f"CAQM HTML length: {len(body)}")
        # Check for GRAP notices or Citizens Charter mentions
        grap_mentions = re.findall(
            r"(?i)(grap|graded response|citizen[\s\w]*charter|stage\s+[iIvV]+|advisory)",
            body,
        )
        print(f"GRAP mentions in CAQM home: {len(grap_mentions)}")
        # Extract pdf links
        pdfs = re.findall(r'href=[\'"]([^\'"]+\.pdf)[\'"]', body)
        print(f"PDF links on CAQM home (first 5): {pdfs[:5]}")
    return res


def probe_cpcb_ccr():
    print("\nTesting CPCB CCR at https://airquality.cpcb.gov.in/AQI_India/ ...")
    res = fetch("https://airquality.cpcb.gov.in/AQI_India/")
    print(f"CPCB CCR status: {res.get('status')}")
    if res.get("status") == 200:
        body = res.get("body", "")
        # Find scripts
        scripts = re.findall(r'<script[^>]+src=[\'"]([^\'"]+)[\'"]', body)
        print("Scripts referenced:", scripts)

        # Check for base href or asset paths
        base = re.findall(r'<base\s+href=[\'"]([^\'"]+)[\'"]', body)
        print("Base href:", base)

        # Let's see if scripts can be fetched to discover API endpoints
        for s in scripts:
            script_url = (
                s
                if s.startswith("http")
                else f"https://airquality.cpcb.gov.in/AQI_India/{s.lstrip('/')}"
            )
            print(f"Inspecting script: {script_url}")
            s_res = fetch(script_url)
            if s_res.get("status") == 200:
                s_body = s_res.get("body", "")
                endpoints = set(
                    re.findall(
                        r'[\'"`](https?://[^\'"`]+|/[a-zA-Z0-9_\-\.]+(?:/[a-zA-Z0-9_\-\.]+)+)[\'"`]',
                        s_body,
                    )
                )
                api_candidates = [
                    e
                    for e in endpoints
                    if any(
                        k in e.lower()
                        for k in [
                            "api",
                            "aqi",
                            "station",
                            "city",
                            "state",
                            "caaqms",
                            "cpcb",
                        ]
                    )
                ]
                print(f"  Found {len(api_candidates)} candidate endpoints")
                if api_candidates:
                    print(f"  Sample: {api_candidates[:5]}")
    return res


def probe_cpcb_bulletin():
    print("\nTesting CPCB Daily AQI Bulletin ...")
    # CPCB publishes daily 4PM AQI bulletin
    # Example URL structure: https://cpcb.nic.in/upload/Downloads/AQI_Bulletin_...
    res = fetch(
        "https://cpcb.nic.in/air-quality-data/",
        headers={"Accept": "text/html"},
    )
    print(f"CPCB air-quality-data status: {res.get('status')}")
    return res


if __name__ == "__main__":
    caqm_res = probe_caqm()
    cpcb_res = probe_cpcb_ccr()
    bulletin_res = probe_cpcb_bulletin()
