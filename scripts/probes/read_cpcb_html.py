"""Read CPCB CCR HTML and inspect all assets"""

import re
import ssl
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    "https://airquality.cpcb.gov.in/AQI_India/",
    headers={"User-Agent": "Mozilla/5.0"},
)
try:
    with urllib.request.urlopen(req, context=ctx, timeout=12) as r:
        html = r.read().decode("utf-8", errors="replace")
        print("HTML content:\n", html)
except Exception as e:
    print("Error:", e)
