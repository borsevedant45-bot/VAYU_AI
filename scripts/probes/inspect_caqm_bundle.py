"""Inspect the CAQM Angular bundle for public retrieval endpoints."""

from __future__ import annotations

import re

import httpx

BUNDLE_URL = "https://caqm.nic.in/main-7NFQFDCY.js"


def main() -> None:
    response = httpx.get(
        BUNDLE_URL,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0 (read-only VAYU probe)"},
    )
    print(f"status={response.status_code} bytes={len(response.content)}")
    text = response.text
    absolute = sorted(set(re.findall(r"https?://[^\s\"'`]+", text)))
    print(f"absolute_urls={len(absolute)}")
    for url in absolute[:40]:
        print(" ", url[:240])
    api_paths = sorted(
        set(
            re.findall(
                r"[\"'`](/?(?:api|FileUploadDomain|WebsiteDocument)[^\"'`\s]*)",
                text,
                flags=re.IGNORECASE,
            )
        )
    )
    print(f"api_or_document_paths={len(api_paths)}")
    for path in api_paths[:60]:
        print(" ", path[:240])
    for token in ("grapOrders", "GetOrder", "OrderList", "orders", "apiUrl", "baseUrl"):
        print(f"{token}: {text.lower().count(token.lower())}")


if __name__ == "__main__":
    main()
