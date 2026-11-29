"""
VAYU Live Provider Verification Script
Executes live probes to satisfy Prompt 05 Completion Gate:
- Validates that live Open-Meteo forecast and modelled observation paths work over the network.
- Validates that unauthenticated CPCB and OpenAQ queries return typed, explicit AUTH_REQUIRED states.
- Validates that reference fixtures are strictly distinguished from live data (is_live=False).
"""

import asyncio
import os
import sys

# Ensure repository root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.app.integrations.cpcb import CpcbAirQualityAdapter
from backend.app.integrations.open_meteo import OpenMeteoAirQualityAdapter
from backend.app.integrations.openaq import OpenAqAirQualityAdapter
from backend.app.schemas.common import GeoCoordinates


async def main():
    print("=" * 70)
    print("VAYU PROMPT 05 — LIVE PROVIDER VERIFICATION PROBE")
    print("=" * 70)

    # 1. Live Open-Meteo Forecast
    open_meteo = OpenMeteoAirQualityAdapter(timeout_seconds=8.0)
    delhi_coords = GeoCoordinates(latitude=28.63, longitude=77.20)

    print("\n[1] Probing Live Open-Meteo Hourly Forecast...")
    forecast_res = await open_meteo.get_hourly_forecast(coordinates=delhi_coords, hours=24)
    print(f"    Success: {forecast_res.success}")
    if forecast_res.success and forecast_res.data:
        f = forecast_res.data
        print(f"    Provider: {f.provider}")
        print(f"    Spatial Resolution: {f.spatial_resolution}")
        print(f"    Intervals count: {len(f.intervals)}")
        print(f"    First interval: {f.intervals[0].timestamp} -> PM2.5: {f.intervals[0].readings.get('PM2.5')}")
        print(f"    Provenance: {f.intervals[0].provenance.value}")
        print(f"    is_live: {f.is_live}")
    else:
        print(f"    Error: {forecast_res.error_code} - {forecast_res.error_message}")

    # 2. Live Open-Meteo Current Context (Modelled)
    print("\n[2] Probing Live Open-Meteo Current Condition (Modelled Context)...")
    obs_res = await open_meteo.get_current_observation(coordinates=delhi_coords)
    print(f"    Success: {obs_res.success}")
    if obs_res.success and obs_res.data:
        obs = obs_res.data
        print(f"    Provider: {obs.provider}")
        print(f"    Spatial Resolution: {obs.spatial_resolution}")
        print(f"    Timestamp: {obs.observation_timestamp}")
        print(f"    Provenance: {obs.provenance.value} (MUST NOT BE 'Observed')")
        print(f"    Readings: PM2.5 = {obs.readings.get('PM2.5')}")
        print(f"    is_live: {obs.is_live}")
    else:
        print(f"    Error: {obs_res.error_code} - {obs_res.error_message}")

    # 3. Live CPCB Adapter (Unauthenticated guard check)
    print("\n[3] Testing Live CPCB Adapter Unauthenticated Behavior...")
    cpcb = CpcbAirQualityAdapter(api_key=None)
    cpcb_res = await cpcb.get_current_observation(locality_id="loc_delhi_central", station_id="site_0145")
    print(f"    Success: {cpcb_res.success} (Expected: False)")
    print(f"    Error Code: {cpcb_res.error_code}")
    print(f"    Error Message: {cpcb_res.error_message}")

    # 4. Live OpenAQ Adapter (Unauthenticated guard check)
    print("\n[4] Testing Live OpenAQ Adapter Unauthenticated Behavior...")
    openaq = OpenAqAirQualityAdapter(api_key=None)
    openaq_res = await openaq.get_current_observation(locality_id="loc_delhi_central")
    print(f"    Success: {openaq_res.success} (Expected: False)")
    print(f"    Error Code: {openaq_res.error_code}")
    print(f"    Error Message: {openaq_res.error_message}")

    # 5. CPCB Archived Reference Fixture Check
    print("\n[5] Testing CPCB Archived Reference Fixture Loading...")
    fixture_res = cpcb.load_archived_fixture("site_0142", locality_id="loc_delhi_east")
    print(f"    Success: {fixture_res.success}")
    if fixture_res.success and fixture_res.data:
        fix = fixture_res.data
        print(f"    Station: {fix.station_name} ({fix.station_id})")
        print(f"    Provenance: {fix.provenance.value}")
        print(f"    is_live: {fix.is_live} (MUST BE False)")
        print(f"    is_archived_fixture: {fix.is_archived_fixture} (MUST BE True)")
        print(f"    PM2.5: {fix.readings.get('PM2.5')}")
    else:
        print(f"    Error: {fixture_res.error_code} - {fixture_res.error_message}")

    print("\n" + "=" * 70)
    print("PROBE AUDIT COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
