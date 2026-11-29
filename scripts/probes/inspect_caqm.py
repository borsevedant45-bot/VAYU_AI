"""Inspect CAQM for orders and GRAP"""

import re
import ssl
import urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    "https://caqm.nic.in/", headers={"User-Agent": "Mozilla/5.0"}
)
try:
    with urllib.request.urlopen(req, context=ctx, timeout=12) as r:
        html = r.read().decode("utf-8", errors="replace")
        # Look for links containing grap, order, citizen, direction, advisory
        links = re.findall(r'<a[^>]+href=[\'"]([^\'"]+)[\'"][^>]*>(.*?)</a>', html, re.DOTALL)
        print(f"Total links found: {len(links)}")
        relevant = []
        for href, text in links:
            clean_text = re.sub(r'\s+', ' ', text).strip()
            if any(k in href.lower() or k in clean_text.lower() for k in ['grap', 'order', 'direction', 'advisory', 'citizen', 'air', 'delhi', 'stage']):
                relevant.append((href, clean_text[:80]))
        print(f"Relevant links: {len(relevant)}")
        for h, t in relevant[:25]:
            print(f"  {h} -> {t}")
except Exception as e:
    print("Error:", e)
