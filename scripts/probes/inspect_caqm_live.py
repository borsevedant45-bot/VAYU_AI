"""Inspect the public CAQM homepage and orders page for retrieval paths."""

from __future__ import annotations

import re

import httpx

URLS = [
    "https://caqm.nic.in/",
    "https://caqm.nic.in/index1.aspx?langid=1&lev=2&lid=4171&lsid=4168",
]


def main() -> None:
    for url in URLS:
        response = httpx.get(
            url,
            timeout=20,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (read-only VAYU probe)"},
        )
        print(f"URL: {url}")
        print(f"status={response.status_code} bytes={len(response.content)}")
        scripts = re.findall(r"<script[^>]+src=[\"']([^\"']+)", response.text)
        print("scripts:", scripts[:15])
        matches = []
        for line in response.text.splitlines():
            lowered = line.lower()
            if any(token in lowered for token in ("grap", "order", "api/", "graph")):
                matches.append(line.strip()[:600])
        print("matching lines:", len(matches))
        for line in matches[:20]:
            print(" ", line)
        print("---")


if __name__ == "__main__":
    main()
