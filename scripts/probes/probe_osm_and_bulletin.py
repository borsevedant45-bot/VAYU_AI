"""Probe Nominatim and CPCB Bulletin downloads"""

import json
import ssl
import urllib.error
import urllib.request

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "VAYU-DataAuditor/1.0 (Research verification for clean air planner; contact research@vayu.local)"
}


def test_nominatim():
    url = "https://nominatim.openstreetmap.org/search?q=Connaught+Place,+Delhi&format=json&limit=1"
    print(f"Testing Nominatim: {url}")
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
            print(f"Nominatim status: {r.status} | Results: {len(data)}")
            if data:
                print(f"  Match: {data[0].get('display_name')} (lat: {data[0].get('lat')}, lon: {data[0].get('lon')})")
            return data
    except Exception as e:
        print(f"Nominatim error: {e}")
        return None


def test_cpcb_bulletin_pdf():
    # Try downloading or probing a recent CPCB AQI bulletin
    # Example format: AQI_Bulletin_20241123.pdf or similar
    url = "https://cpcb.nic.in/upload/Downloads/"
    print(f"Testing CPCB Bulletin repository: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=10) as r:
            print(f"CPCB downloads status: {r.status}")
    except urllib.error.HTTPError as e:
        print(f"CPCB downloads HTTP error: {e.code}")
    except Exception as e:
        print(f"CPCB downloads error: {e}")


if __name__ == "__main__":
    test_nominatim()
    test_cpcb_bulletin_pdf()
