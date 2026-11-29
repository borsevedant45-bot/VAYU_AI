"""Search CPCB CCR Angular chunks for backend API endpoints"""

import re
import ssl
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

chunks = [
    "chunk-FAPX4LLB.js",
    "chunk-TNG7RD35.js",
    "chunk-IH4QFIMW.js",
    "chunk-5M74ANWI.js",
    "chunk-2ISWZT65.js",
    "chunk-XLAB7VVJ.js",
    "chunk-2A2KQXT2.js",
    "chunk-VPYFACD6.js",
    "chunk-7EMZDBVU.js",
]

base_url = "https://airquality.cpcb.gov.in/ccr/"

found_endpoints = set()

for c in chunks:
    url = base_url + c
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            js = r.read().decode("utf-8", errors="replace")
            # Look for urls or path strings
            matches = re.findall(
                r'[\'"`](https?://[^\'"`\s]+|/(?:api|caaqms|ccr|aqi|data|station)[^\'"`\s]*)[\'"`]',
                js,
            )
            for m in matches:
                if not m.endswith(".js") and not m.endswith(".css") and not m.endswith(".woff2"):
                    found_endpoints.add(m)
    except Exception as e:
        print(f"Error reading {c}: {e}")

print(f"Total candidate backend endpoints found: {len(found_endpoints)}")
for ep in sorted(found_endpoints):
    print("  ", ep)
