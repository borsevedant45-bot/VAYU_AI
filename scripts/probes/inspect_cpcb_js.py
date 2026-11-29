"""Inspect CPCB CCR bundle for backend endpoints"""

import re
import ssl
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    "https://airquality.cpcb.gov.in/ccr/main-DDD2RI7D.js",
    headers={"User-Agent": "Mozilla/5.0"},
)
try:
    with urllib.request.urlopen(req, context=ctx, timeout=12) as r:
        js = r.read().decode("utf-8", errors="replace")
        print("JS length:", len(js))
        urls = set(
            re.findall(
                r"https?://[a-zA-Z0-9_\-\.]+(?::[0-9]+)?/[a-zA-Z0-9_\-\./\?=&%]*",
                js,
            )
        )
        print(f"Absolute URLs found: {len(urls)}")
        for u in sorted(urls)[:20]:
            print("  ", u)

        # Look for occurrences of .post or .get or fetch
        ajax_calls = re.findall(
            r"(?:get|post|fetch)\([\"'`]([^\"'`]+)[\"'`]", js
        )
        print(f"Ajax calls found: {len(ajax_calls)}")
        for a in sorted(set(ajax_calls))[:20]:
            print("   call:", a)
except Exception as e:
    print("Error:", e)
