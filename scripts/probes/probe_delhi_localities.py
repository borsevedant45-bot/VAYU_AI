"""Probe Open-Meteo across 5 candidate Delhi pilot localities and generate versioned fixture"""

import json
import ssl
import urllib.request
from datetime import datetime, timezone

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

LOCALITIES = [
    {"id": "loc_delhi_central", "name": "Connaught Place / Mandir Marg", "zone": "Central Delhi", "lat": 28.63, "lon": 77.20, "cpcb_station_name": "Mandir Marg, Delhi - CPCB"},
    {"id": "loc_delhi_east", "name": "Anand Vihar", "zone": "East Delhi", "lat": 28.65, "lon": 77.31, "cpcb_station_name": "Anand Vihar, Delhi - DPCC"},
    {"id": "loc_delhi_south", "name": "R K Puram", "zone": "South Delhi", "lat": 28.56, "lon": 77.18, "cpcb_station_name": "R K Puram, Delhi - DPCC"},
    {"id": "loc_delhi_west", "name": "Punjabi Bagh", "zone": "West Delhi", "lat": 28.67, "lon": 77.12, "cpcb_station_name": "Punjabi Bagh, Delhi - DPCC"},
    {"id": "loc_delhi_north", "name": "Jahangirpuri", "zone": "North Delhi", "lat": 28.73, "lon": 77.17, "cpcb_station_name": "Jahangirpuri, Delhi - DPCC"},
]

def main():
    print("Testing Open-Meteo across 5 Delhi candidate localities...")
    results = {}
    
    for loc in LOCALITIES:
        url = (
            f"https://air-quality-api.open-meteo.com/v1/air-quality?"
            f"latitude={loc['lat']}&longitude={loc['lon']}&"
            f"hourly=pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide,european_aqi,us_aqi&"
            f"current=pm2_5,pm10,european_aqi,us_aqi&"
            f"timezone=Asia%2FKolkata&forecast_days=2"
        )
        print(f"Fetching {loc['name']} ({loc['lat']}, {loc['lon']}) ...", end=" ")
        req = urllib.request.Request(url, headers={"User-Agent": "VAYU-Auditor/1.0"})
        with urllib.request.urlopen(req, context=CTX, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
            results[loc["id"]] = {
                "locality": loc,
                "provenance": {
                    "source": "Open-Meteo Air Quality API",
                    "model": "CAMS Global / ECMWF weather models",
                    "label": "Modelled",  # Current is modelled; future is Forecast
                    "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                    "endpoint": "https://air-quality-api.open-meteo.com/v1/air-quality"
                },
                "response": data
            }
            curr = data.get("current", {})
            print(f"Status: {r.status} | Current Modelled PM2.5: {curr.get('pm2_5')} µg/m³ | US AQI: {curr.get('us_aqi')}")

    # Save fixture
    fixture_path = "data/fixtures/delhi_open_meteo_probe_fixture.json"
    import os
    os.makedirs("data/fixtures", exist_ok=True)
    with open(fixture_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved versioned fixture to {fixture_path}")

if __name__ == "__main__":
    main()
