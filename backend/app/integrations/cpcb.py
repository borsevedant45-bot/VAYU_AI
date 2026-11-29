"""
VAYU CPCB / CAAQMS Air Quality Provider Adapter
Documentation: https://cpcb.nic.in/air-quality-data/ and https://api.data.gov.in/

Mandatory Invariants:
- Access Path: Only documented official paths (data.gov.in CAAQMS resource).
- If unauthenticated or credentials missing: MUST return explicit typed ProviderUnavailableReason.AUTH_REQUIRED.
- Never invent endpoints or scrape unofficial web portals.
- Offline/Verification Path: Loads authentic versioned reference fixtures from data/fixtures/cpcb_delhi_station_fixture.json,
  explicitly labelled is_live=False, is_archived_fixture=True.
- Provenance: Physical station readings MUST be labelled ProvenanceLabel.OBSERVED.
"""

import json
import os
from datetime import datetime, timezone
from typing import Dict, Optional
from backend.app.core.config import settings
from backend.app.integrations.base import BaseAirQualityProvider
from backend.app.schemas.air_quality import (
    NormalizedForecast,
    NormalizedObservation,
    PollutantReading,
    ProviderResponse,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates, PollutantType, ProvenanceLabel, StandardUnit

_SETTING_DEFAULT = object()


class CpcbAirQualityAdapter(BaseAirQualityProvider):
    """
    Adapter for Central Pollution Control Board (CPCB) / CAAQMS Indian station network.
    """

    DATA_GOV_IN_RESOURCE_URL = "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
    DEFAULT_FIXTURE_PATH = os.path.join("data", "fixtures", "cpcb_delhi_station_fixture.json")
    SPATIAL_RESOLUTION_DISCLOSURE = "Physical Monitoring Station Point"

    def __init__(
        self,
        api_key: Optional[str] = _SETTING_DEFAULT,
        timeout_seconds: float = 5.0,
        fixture_path: Optional[str] = None,
    ):
        self.api_key = settings.DATA_GOV_IN_API_KEY if api_key is _SETTING_DEFAULT else api_key
        self.timeout_seconds = timeout_seconds
        self.fixture_path = fixture_path or self.DEFAULT_FIXTURE_PATH

    @property
    def provider_identity(self) -> str:
        return "CPCB"

    @property
    def default_provenance(self) -> ProvenanceLabel:
        return ProvenanceLabel.OBSERVED

    def load_archived_fixture(
        self,
        station_id: str,
        locality_id: Optional[str] = None,
    ) -> ProviderResponse[NormalizedObservation]:
        """
        Load authentic, versioned CAAQMS observation fixture.
        Explicitly marked is_live=False, is_archived_fixture=True.
        """
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        if not os.path.exists(self.fixture_path):
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.PROVIDER_ERROR,
                error_message=f"CPCB fixture file not found at {self.fixture_path}",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

        try:
            with open(self.fixture_path, "r", encoding="utf-8") as f:
                data = json.load(f, object_pairs_hook=self._reject_duplicate_keys)

            if not isinstance(data, dict):
                raise ValueError("Fixture root must be an object")
            metadata = data.get("_metadata", {})
            if not isinstance(metadata, dict):
                raise ValueError("Fixture metadata must be an object")
            if metadata.get("is_live") is not False or metadata.get("is_archived_fixture") is not True:
                raise ValueError("Fixture metadata must identify an archived, non-live record")
            stations = data.get("stations")
            if not isinstance(stations, list) or not all(isinstance(station, dict) for station in stations):
                raise ValueError("Fixture stations must be a list of objects")
            matches = [s for s in stations if s.get("station_id") == station_id]
            if len(matches) > 1:
                raise ValueError(f"Fixture contains duplicate records for station {station_id}")
            target = matches[0] if matches else None

            if not target:
                return ProviderResponse(
                    success=False,
                    error_code=ProviderUnavailableReason.STATION_NOT_FOUND,
                    error_message=f"Station ID '{station_id}' not found in CPCB reference fixture",
                    provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc,
                )

            # Parse metrics
            readings: Dict[PollutantType, PollutantReading] = {}
            metrics = target.get("metrics", {})
            if not isinstance(metrics, dict):
                raise ValueError("Fixture station metrics must be an object")

            pollutant_map = {
                "PM2.5": PollutantType.PM2_5,
                "PM10": PollutantType.PM10,
                "NO2": PollutantType.NO2,
                "SO2": PollutantType.SO2,
                "CO": PollutantType.CO,
                "O3": PollutantType.O3,
                "NH3": PollutantType.NH3,
                "Pb": PollutantType.PB,
            }

            for p_str, r_data in metrics.items():
                if p_str in pollutant_map:
                    if not isinstance(r_data, dict) or "value" not in r_data or "unit" not in r_data:
                        raise ValueError(f"Fixture reading for {p_str} is missing value or unit")
                    p_type = pollutant_map[p_str]
                    unit_str = r_data["unit"]
                    if unit_str not in ("mg/m³", "µg/m³", "μg/m³"):
                        raise ValueError(f"Unsupported unit for {p_str}: {unit_str}")
                    raw_value = r_data["value"]
                    if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
                        raise ValueError(f"Fixture value for {p_str} must be numeric")
                    unit_enum = StandardUnit.MG_M3 if unit_str == "mg/m³" else StandardUnit.UG_M3
                    readings[p_type] = PollutantReading(
                        pollutant=p_type,
                        value=raw_value,
                        unit=unit_enum,
                        averaging_period=r_data.get("averaging_period"),
                        sub_index=r_data.get("sub_index"),
                        status=r_data.get("status", "Active"),
                    )

            if not readings:
                raise ValueError("Fixture station contains no supported pollutant readings")

            coords_data = target.get("coordinates", {})
            if not isinstance(coords_data, dict) or not all(
                isinstance(coords_data.get(axis), (int, float)) and not isinstance(coords_data.get(axis), bool)
                for axis in ("latitude", "longitude")
            ):
                raise ValueError("Fixture station must provide numeric latitude and longitude")
            coords = GeoCoordinates(
                latitude=coords_data["latitude"],
                longitude=coords_data["longitude"],
            )

            obs = NormalizedObservation(
                provider="CPCB",
                station_id=station_id,
                station_name=target.get("station_name"),
                locality_id=locality_id or target.get("locality"),
                source_identity="CPCB/CAAQMS archived reference fixture",
                coordinates=coords,
                observation_timestamp=target.get("observation_timestamp_ist", "2026-11-23T16:00:00+05:30"),
                retrieval_timestamp=retrieval_utc,
                readings=readings,
                provenance=ProvenanceLabel.OBSERVED,
                spatial_resolution=self.SPATIAL_RESOLUTION_DISCLOSURE,
                data_quality_status="archived_fixture; not live; source timestamp retained",
                is_live=False,  # Invariant: Never claim fixture is live
                is_archived_fixture=True,
            )

            return ProviderResponse(
                success=True,
                data=obs,
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

        except (ValueError, TypeError, KeyError) as exc:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.MALFORMED_PAYLOAD,
                error_message=f"Failed to parse CPCB fixture: {str(exc)}",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

    @staticmethod
    def _reject_duplicate_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Fixture contains duplicate JSON field: {key}")
            result[key] = value
        return result

    async def get_current_observation(
        self,
        locality_id: Optional[str] = None,
        station_id: Optional[str] = None,
        coordinates: Optional[GeoCoordinates] = None,
    ) -> ProviderResponse[NormalizedObservation]:
        """Return a precise unavailable state until the live response contract is verified."""
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        if not self.api_key:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.AUTH_REQUIRED,
                error_message="Live CPCB CAAQMS feed requires DATA_GOV_IN_API_KEY. Direct portal API requires web session tokens. Key not configured.",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )
        return ProviderResponse(
            success=False,
            error_code=ProviderUnavailableReason.PROVIDER_ERROR,
            error_message=(
                "CPCB data.gov.in requires a registered API key, and Prompt 01 did not capture a verified "
                "live CAAQMS record schema. The adapter will not query or normalize unverified records."
            ),
            provider_identity=self.provider_identity,
            retrieval_timestamp=retrieval_utc,
        )

    async def get_hourly_forecast(
        self,
        coordinates: GeoCoordinates,
        hours: int = 24,
    ) -> ProviderResponse[NormalizedForecast]:
        """CPCB does not publish programmatic numerical forecasts (observations only)."""
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        return ProviderResponse(
            success=False,
            error_code=ProviderUnavailableReason.PROVIDER_ERROR,
            error_message="CPCB provides ground station observations only. Use Open-Meteo for atmospheric forecast projections.",
            provider_identity=self.provider_identity,
            retrieval_timestamp=retrieval_utc,
        )

    async def health_check(self) -> ProviderResponse[dict]:
        """Report live-feed availability separately from archived fixture presence."""
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        fixture_exists = os.path.exists(self.fixture_path)
        return ProviderResponse(
            success=False,
            data={
                "provider": self.provider_identity,
                "fixture_available": fixture_exists,
                "live_feed_available": False,
            },
            error_code=(
                ProviderUnavailableReason.AUTH_REQUIRED
                if not self.api_key
                else ProviderUnavailableReason.PROVIDER_ERROR
            ),
            error_message=(
                "Live CPCB access requires DATA_GOV_IN_API_KEY; archived fixture presence is reported separately."
                if not self.api_key
                else "Live CPCB payload schema is not verified; configured credentials do not enable live retrieval."
            ),
            provider_identity=self.provider_identity,
            retrieval_timestamp=retrieval_utc,
        )
