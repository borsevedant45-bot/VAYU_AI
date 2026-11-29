"""Test candidate CPCB and CAQM internal endpoints found in CCR bundle"""

import json
import ssl
import urllib.error
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://airquality.cpcb.gov.in/AQI_India/",
    "Origin": "https://airquality.cpcb.gov.in",
}


def test_endpoint(name, url, method="GET", data=None):
    print(f"Testing {name}: {url} ...")
    body = json.dumps(data).encode("utf-8") if data else None
    headers = dict(HEADERS)
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, headers=headers, data=body, method=method)
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            content = r.read().decode("utf-8", errors="replace")
            print(f"  Status: {r.status} | Length: {len(content)}")
            try:
                js = json.loads(content)
                print(f"  JSON keys: {list(js.keys()) if isinstance(js, dict) else len(js)}")
                if isinstance(js, dict):
                    print(f"  Sample: {str(js)[:200]}")
                elif isinstance(js, list) and js:
                    print(f"  Sample item 0: {str(js[0])[:200]}")
            except Exception:
                print(f"  Non-JSON preview: {content[:150]}")
    except urllib.error.HTTPError as e:
        print(f"  HTTPError: {e.code} {e.reason}")
    except Exception as e:
        print(f"  Error: {e}")


if __name__ == "__main__":
    # CAQM GRAP schedule
    test_endpoint("CAQM GRAP Schedule", "https://caqm.nic.in/landingpage/pages/grap/grap-schedule")

    # CPCB projectworkflow custom query
    test_endpoint("CPCB projectworkflow query", "https://airquality.cpcb.gov.in/projectworkflow/client/custom/query/", method="POST", data={})

    # CPCB insight proxy
    test_endpoint("CPCB insight proxy", "https://airquality.cpcb.gov.in/insight_proxy_api_v2_0/service.php")
