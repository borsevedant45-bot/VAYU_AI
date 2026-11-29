"""
VAYU Open-Meteo Air Quality Provider Adapter
Documentation: https://open-meteo.com/en/docs/air-quality-api

Mandatory Invariants:
- Spatial Resolution: ~45 km grid (CAMS Global) MUST be explicitly disclosed.
- Current conditions MUST be labelled ProvenanceLabel.MODELLED (never Observed).
- Hourly future projections MUST be labelled ProvenanceLabel.FORECAST.
- Bounded timeout and non-infinite retry with exponential backoff on 5xx/network errors only.
"""

import asyncio
import json
from datetime import datetime, timezone
from typing import Dict, List, Optional
import httpx
from pydantic import ValidationError
from backend.app.integrations.base import BaseAirQualityProvider
from backend.app.schemas.air_quality import (
    HourlyForecastInterval,
    NormalizedForecast,
    NormalizedObservation,
    PollutantReading,
    ProviderResponse,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates, PollutantType, ProvenanceLabel, StandardUnit


class OpenMeteoAirQualityAdapter(BaseAirQualityProvider):
    """Adapter for Open-Meteo Air Quality API (CAMS Global atmospheric model)."""

    BASE_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
    SPATIAL_RESOLUTION_DISCLOSURE = "~45 km grid (CAMS Global)"
    SOURCE_IDENTITY = "Open-Meteo Air Quality API / CAMS Global"
    MAX_CURRENT_AGE_SECONDS = 3 * 60 * 60
    MAX_RETRIES = 2
    MAX_TIMEOUT_SECONDS = 30.0

    def __init__(self, timeout_seconds: float = 5.0, max_retries: int = 1,
                 transport: Optional[httpx.AsyncBaseTransport] = None):
        if not 0 < timeout_seconds <= self.MAX_TIMEOUT_SECONDS:
            raise ValueError(f"timeout_seconds must be greater than 0 and at most {self.MAX_TIMEOUT_SECONDS}")
        if max_retries < 0:
            raise ValueError("max_retries cannot be negative")
        self.timeout_seconds = timeout_seconds
        self.max_retries = min(max_retries, self.MAX_RETRIES)
        self.transport = transport

    @property
    def provider_identity(self) -> str:
        return "Open-Meteo"

    @property
    def default_provenance(self) -> ProvenanceLabel:
        return ProvenanceLabel.MODELLED

    async def _request_with_retry(self, params: dict) -> httpx.Response:
        """Retry only transient failures, with a strict attempt cap and timeout."""
        attempts = 0
        last_exception = None

        while attempts <= self.max_retries:
            attempts += 1
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds, transport=self.transport) as client:
                    response = await client.get(self.BASE_URL, params=params)
                    if response.status_code >= 500:
                        response.raise_for_status()
                    return response
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_exception = exc
                if attempts <= self.max_retries:
                    await asyncio.sleep(0.5 * attempts)
            except httpx.HTTPStatusError as exc:
                last_exception = exc
                if exc.response.status_code >= 500 and attempts <= self.max_retries:
                    await asyncio.sleep(0.5 * attempts)
                else:
                    raise

        raise last_exception or httpx.RequestError("Request failed after retries")

    def _normalize_co_value(self, raw_value: float, raw_unit: str) -> PollutantReading:
        """
        Normalize Carbon Monoxide to mg/m³.
        Open-Meteo returns CO in µg/m³; CPCB uses mg/m³.
        """
        if raw_unit in ("μg/m³", "µg/m³"):
            co_mg = round(raw_value / 1000.0, 3)
            return PollutantReading(
                pollutant=PollutantType.CO,
                value=co_mg,
                unit=StandardUnit.MG_M3,
                averaging_period="1h",
                status="Active",
            )
        if raw_unit != "mg/m³":
            raise ValueError(f"Unsupported CO unit from Open-Meteo: {raw_unit!r}")
        return PollutantReading(
            pollutant=PollutantType.CO,
            value=raw_value,
            unit=StandardUnit.MG_M3,
            averaging_period="1h",
            status="Active",
        )

    @staticmethod
    def _timestamp(value: object, field: str) -> str:
        if not isinstance(value, str) or not value:
            raise ValueError(f"Malformed Open-Meteo payload: missing {field}")
        normalized = value
        # The request fixes timezone=Asia/Kolkata; local wall times need that
        # explicit offset restored before becoming an absolute timestamp.
        suffix = value[10:] if len(value) > 10 else ""
        if "T" in value and not value.endswith("Z") and "+" not in suffix and "-" not in suffix:
            normalized = f"{value}+05:30"
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(f"Open-Meteo {field} must include a timezone")
        return parsed.isoformat()

    @staticmethod
    def _decode_json(response: httpx.Response) -> dict:
        def reject_duplicate_keys(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError(f"Duplicate JSON field: {key}")
                result[key] = value
            return result

        payload = json.loads(response.content, object_pairs_hook=reject_duplicate_keys)
        if not isinstance(payload, dict):
            raise ValueError("Provider JSON root must be an object")
        return payload

    @staticmethod
    def _provider_coordinates(data: dict) -> GeoCoordinates:
        if "latitude" not in data or "longitude" not in data:
            raise ValueError("Open-Meteo response is missing resolved grid coordinates")
        for coordinate in (data["latitude"], data["longitude"]):
            if isinstance(coordinate, bool) or not isinstance(coordinate, (int, float)):
                raise ValueError("Open-Meteo grid coordinates must be numeric")
        return GeoCoordinates(latitude=data["latitude"], longitude=data["longitude"])

    @staticmethod
    def _numeric_value(value: object, field: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Open-Meteo {field} must be a numeric value")
        return float(value)

    def parse_current_response(self, data: dict, coordinates: GeoCoordinates) -> NormalizedObservation:
        """Parse Open-Meteo current condition payload into NormalizedObservation."""
        current = data.get("current")
        current_units = data.get("current_units")
        if not isinstance(current, dict) or not isinstance(current_units, dict):
            raise ValueError("Malformed Open-Meteo payload: current and current_units objects are required")
        obs_time = self._timestamp(current.get("time"), "current.time")
        resolved_coordinates = self._provider_coordinates(data)

        readings: Dict[PollutantType, PollutantReading] = {}

        def add_concentration(key: str, pollutant: PollutantType) -> None:
            value = current.get(key)
            if value is None:
                return
            unit = current_units.get(key)
            if unit not in ("μg/m³", "µg/m³"):
                raise ValueError(f"Unsupported or missing Open-Meteo unit for {key}: {unit!r}")
            readings[pollutant] = PollutantReading(
                pollutant=pollutant, value=self._numeric_value(value, key), unit=StandardUnit.UG_M3,
                averaging_period="1h", status="modelled",
            )

        for key, pollutant in (("pm2_5", PollutantType.PM2_5), ("pm10", PollutantType.PM10),
                               ("nitrogen_dioxide", PollutantType.NO2), ("sulphur_dioxide", PollutantType.SO2),
                               ("ozone", PollutantType.O3)):
            add_concentration(key, pollutant)
        if "carbon_monoxide" in current and current["carbon_monoxide"] is not None:
            raw_co_unit = current_units.get("carbon_monoxide")
            if raw_co_unit is None:
                raise ValueError("Open-Meteo current carbon_monoxide unit is missing")
            readings[PollutantType.CO] = self._normalize_co_value(
                self._numeric_value(current["carbon_monoxide"], "carbon_monoxide"), raw_co_unit
            )

        if not readings:
            raise ValueError("Malformed Open-Meteo payload: current contains no supported pollutant readings")
        retrieval_utc = datetime.now(timezone.utc).isoformat()

        return NormalizedObservation(
            provider="Open-Meteo",
            source_identity=self.SOURCE_IDENTITY,
            coordinates=resolved_coordinates,
            observation_timestamp=obs_time,
            retrieval_timestamp=retrieval_utc,
            readings=readings,
            provenance=ProvenanceLabel.MODELLED,  # Invariant: NEVER Observed
            spatial_resolution=self.SPATIAL_RESOLUTION_DISCLOSURE,
            data_quality_status="recorded_fixture; schema validated; modelled product",
            is_live=False,
            is_archived_fixture=True,
        )

    def parse_forecast_response(
        self, data: dict, coordinates: GeoCoordinates, as_of: Optional[datetime] = None
    ) -> NormalizedForecast:
        """Parse Open-Meteo hourly forecast series into NormalizedForecast."""
        hourly = data.get("hourly")
        hourly_units = data.get("hourly_units")
        if not isinstance(hourly, dict) or not isinstance(hourly_units, dict):
            raise ValueError("Malformed Open-Meteo payload: hourly and hourly_units objects are required")
        resolved_coordinates = self._provider_coordinates(data)
        times = hourly.get("time")

        if not isinstance(times, list) or not times:
            raise ValueError("Malformed Open-Meteo payload: missing 'hourly.time'")

        pm25_vals = hourly.get("pm2_5", [])
        pm10_vals = hourly.get("pm10", [])
        no2_vals = hourly.get("nitrogen_dioxide", [])
        so2_vals = hourly.get("sulphur_dioxide", [])
        co_vals = hourly.get("carbon_monoxide", [])
        o3_vals = hourly.get("ozone", [])

        for key, values in (("pm2_5", pm25_vals), ("pm10", pm10_vals), ("nitrogen_dioxide", no2_vals),
                            ("sulphur_dioxide", so2_vals), ("carbon_monoxide", co_vals), ("ozone", o3_vals)):
            if not isinstance(values, list) or len(values) != len(times):
                raise ValueError(f"Malformed Open-Meteo hourly payload: {key} must align with every timestamp")
            if values and any(value is not None for value in values):
                allowed = ("μg/m³", "µg/m³", "mg/m³") if key == "carbon_monoxide" else ("μg/m³", "µg/m³")
                if hourly_units.get(key) not in allowed:
                    raise ValueError(f"Unsupported or missing Open-Meteo unit for {key}: {hourly_units.get(key)!r}")

        intervals: List[HourlyForecastInterval] = []

        forecast_as_of = as_of or datetime.now(timezone.utc)
        if forecast_as_of.tzinfo is None or forecast_as_of.utcoffset() is None:
            raise ValueError("Forecast reference time must include a timezone")
        normalized_times = [self._timestamp(value, f"hourly.time[{index}]") for index, value in enumerate(times)]
        parsed_times = [datetime.fromisoformat(value) for value in normalized_times]
        if parsed_times != sorted(parsed_times) or len(set(parsed_times)) != len(parsed_times):
            raise ValueError("Open-Meteo forecast timestamps must be unique and chronological")

        for i in range(len(times)):
            t_str = normalized_times[i]
            if datetime.fromisoformat(t_str) <= forecast_as_of:
                continue

            r_dict: Dict[PollutantType, PollutantReading] = {}
            if i < len(pm25_vals) and pm25_vals[i] is not None:
                r_dict[PollutantType.PM2_5] = PollutantReading(
                    pollutant=PollutantType.PM2_5,
                    value=self._numeric_value(pm25_vals[i], "hourly.pm2_5"),
                    unit=StandardUnit.UG_M3,
                    averaging_period="1h",
                )
            if i < len(pm10_vals) and pm10_vals[i] is not None:
                r_dict[PollutantType.PM10] = PollutantReading(
                    pollutant=PollutantType.PM10,
                    value=self._numeric_value(pm10_vals[i], "hourly.pm10"),
                    unit=StandardUnit.UG_M3,
                    averaging_period="1h",
                )
            if i < len(no2_vals) and no2_vals[i] is not None:
                r_dict[PollutantType.NO2] = PollutantReading(
                    pollutant=PollutantType.NO2,
                    value=self._numeric_value(no2_vals[i], "hourly.nitrogen_dioxide"),
                    unit=StandardUnit.UG_M3,
                    averaging_period="1h",
                )
            if i < len(so2_vals) and so2_vals[i] is not None:
                r_dict[PollutantType.SO2] = PollutantReading(
                    pollutant=PollutantType.SO2,
                    value=self._numeric_value(so2_vals[i], "hourly.sulphur_dioxide"),
                    unit=StandardUnit.UG_M3,
                    averaging_period="1h",
                )
            if i < len(o3_vals) and o3_vals[i] is not None:
                r_dict[PollutantType.O3] = PollutantReading(
                    pollutant=PollutantType.O3,
                    value=self._numeric_value(o3_vals[i], "hourly.ozone"),
                    unit=StandardUnit.UG_M3,
                    averaging_period="1h",
                )
            if i < len(co_vals) and co_vals[i] is not None:
                raw_unit = hourly_units.get("carbon_monoxide")
                r_dict[PollutantType.CO] = self._normalize_co_value(
                    self._numeric_value(co_vals[i], "hourly.carbon_monoxide"), raw_unit
                )

            intervals.append(
                HourlyForecastInterval(
                    timestamp=t_str,
                    readings=r_dict,
                    provenance=ProvenanceLabel.FORECAST,
                )
            )
            if not r_dict:
                raise ValueError(f"Open-Meteo forecast interval {t_str} contains no supported pollutant values")

        if not intervals:
            raise ValueError("Open-Meteo payload contains no future forecast intervals")
        retrieval_utc = datetime.now(timezone.utc).isoformat()

        return NormalizedForecast(
            provider="Open-Meteo",
            source_identity=self.SOURCE_IDENTITY,
            coordinates=resolved_coordinates,
            retrieval_timestamp=retrieval_utc,
            spatial_resolution=self.SPATIAL_RESOLUTION_DISCLOSURE,
            intervals=intervals,
            data_quality_status="recorded_fixture; schema validated; model forecast",
            is_live=False,
            is_archived_fixture=True,
        )

    async def get_current_observation(
        self,
        locality_id: Optional[str] = None,
        station_id: Optional[str] = None,
        coordinates: Optional[GeoCoordinates] = None,
    ) -> ProviderResponse[NormalizedObservation]:
        """Fetch current atmospheric model assimilation (ProvenanceLabel.MODELLED)."""
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        if not coordinates:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.PROVIDER_ERROR,
                error_message="Coordinates required for Open-Meteo query",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

        params = {
            "latitude": coordinates.latitude,
            "longitude": coordinates.longitude,
            "current": "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide",
            "timezone": "Asia/Kolkata",
        }

        try:
            resp = await self._request_with_retry(params)
            if resp.status_code == 429:
                return ProviderResponse(
                    success=False,
                    error_code=ProviderUnavailableReason.RATE_LIMITED,
                    error_message="Open-Meteo rate limit exceeded (HTTP 429)",
                    provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc,
                )
            if resp.status_code != 200:
                return ProviderResponse(
                    success=False,
                    error_code=ProviderUnavailableReason.PROVIDER_ERROR,
                    error_message=f"Open-Meteo Air Quality API returned HTTP {resp.status_code}",
                    provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc,
                )

            try:
                data = self._decode_json(resp)
            except ValueError:
                return ProviderResponse(success=False, error_code=ProviderUnavailableReason.MALFORMED_PAYLOAD,
                    error_message="Open-Meteo returned malformed JSON", provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc)
            norm = self.parse_current_response(data, coordinates)
            age_seconds = (datetime.now(timezone.utc) - datetime.fromisoformat(norm.observation_timestamp)).total_seconds()
            if age_seconds < -300 or age_seconds > self.MAX_CURRENT_AGE_SECONDS:
                return ProviderResponse(success=False, error_code=ProviderUnavailableReason.STALE_OBSERVATION,
                    error_message="Open-Meteo current value is outside the accepted 3-hour freshness window",
                    provider_identity=self.provider_identity, retrieval_timestamp=retrieval_utc)
            norm.locality_id = locality_id
            norm.is_live = True
            norm.is_archived_fixture = False
            norm.data_quality_status = "live provider payload validated; modelled current"
            return ProviderResponse(
                success=True,
                data=norm,
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

        except httpx.TimeoutException:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.TIMEOUT,
                error_message=f"Open-Meteo connection timed out after {self.timeout_seconds}s",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )
        except (ValueError, ValidationError, TypeError, KeyError):
            return ProviderResponse(success=False, error_code=ProviderUnavailableReason.MALFORMED_PAYLOAD,
                error_message="Open-Meteo current payload failed schema, unit, timestamp, or range validation",
                provider_identity=self.provider_identity, retrieval_timestamp=retrieval_utc)
        except httpx.RequestError:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.NETWORK_ERROR,
                error_message="Open-Meteo network request failed",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

    async def get_hourly_forecast(
        self,
        coordinates: GeoCoordinates,
        hours: int = 24,
    ) -> ProviderResponse[NormalizedForecast]:
        """Fetch hourly forecast projection."""
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        if not isinstance(hours, int) or isinstance(hours, bool) or not 1 <= hours <= 168:
            return ProviderResponse(success=False, error_code=ProviderUnavailableReason.PROVIDER_ERROR,
                error_message="Forecast horizon must be an integer from 1 through 168 hours",
                provider_identity=self.provider_identity, retrieval_timestamp=retrieval_utc)
        forecast_days = max(1, (hours // 24) + 1)
        params = {
            "latitude": coordinates.latitude,
            "longitude": coordinates.longitude,
            "hourly": "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,sulphur_dioxide",
            "timezone": "Asia/Kolkata",
            "forecast_days": forecast_days,
        }

        try:
            resp = await self._request_with_retry(params)
            if resp.status_code == 429:
                return ProviderResponse(
                    success=False,
                    error_code=ProviderUnavailableReason.RATE_LIMITED,
                    error_message="Open-Meteo rate limit exceeded (HTTP 429)",
                    provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc,
                )
            if resp.status_code != 200:
                return ProviderResponse(
                    success=False,
                    error_code=ProviderUnavailableReason.PROVIDER_ERROR,
                    error_message=f"Open-Meteo Air Quality API returned HTTP {resp.status_code}",
                    provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc,
                )

            try:
                data = self._decode_json(resp)
            except ValueError:
                return ProviderResponse(success=False, error_code=ProviderUnavailableReason.MALFORMED_PAYLOAD,
                    error_message="Open-Meteo returned malformed JSON", provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc)
            norm = self.parse_forecast_response(
                data, coordinates, as_of=datetime.fromisoformat(retrieval_utc)
            )
            current_utc = datetime.now(timezone.utc)
            norm.intervals = [
                interval for interval in norm.intervals
                if datetime.fromisoformat(interval.timestamp) > current_utc
            ]
            if not norm.intervals:
                return ProviderResponse(
                    success=False,
                    error_code=ProviderUnavailableReason.STALE_OBSERVATION,
                    error_message="No future forecast intervals remain by the time the provider response was validated",
                    provider_identity=self.provider_identity,
                    retrieval_timestamp=retrieval_utc,
                )
            norm.is_live = True
            norm.is_archived_fixture = False
            norm.data_quality_status = "live provider payload validated; model forecast"
            # Truncate to requested hours if needed
            if len(norm.intervals) > hours:
                norm.intervals = norm.intervals[:hours]

            return ProviderResponse(
                success=True,
                data=norm,
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

        except httpx.TimeoutException:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.TIMEOUT,
                error_message=f"Open-Meteo forecast timed out after {self.timeout_seconds}s",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )
        except (ValueError, ValidationError, TypeError, KeyError):
            return ProviderResponse(success=False, error_code=ProviderUnavailableReason.MALFORMED_PAYLOAD,
                error_message="Open-Meteo forecast payload failed schema, unit, timestamp, or range validation",
                provider_identity=self.provider_identity, retrieval_timestamp=retrieval_utc)
        except httpx.RequestError:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.NETWORK_ERROR,
                error_message="Open-Meteo forecast request failed due to a network error",
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieval_utc,
            )

    async def health_check(self) -> ProviderResponse[dict]:
        """Perform lightweight health check."""
        retrieval_utc = datetime.now(timezone.utc).isoformat()
        coords = GeoCoordinates(latitude=28.63, longitude=77.20)
        res = await self.get_current_observation(coordinates=coords)
        return ProviderResponse(
            success=res.success,
            data={"status": "reachable" if res.success else "unreachable", "provider": self.provider_identity},
            error_code=res.error_code,
            error_message=res.error_message,
            provider_identity=self.provider_identity,
            retrieval_timestamp=retrieval_utc,
        )
