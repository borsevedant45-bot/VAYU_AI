"""Read-only provider adapter for the checked-in Open-Meteo replay capture."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from pydantic import ValidationError

from backend.app.integrations.base import BaseAirQualityProvider
from backend.app.integrations.open_meteo import OpenMeteoAirQualityAdapter
from backend.app.schemas.air_quality import (
    NormalizedForecast,
    NormalizedObservation,
    ProviderResponse,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates, ProvenanceLabel


_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ARCHIVE_PATH = _ROOT / "data" / "fixtures" / "delhi_open_meteo_probe_fixture.json"
MAX_ARCHIVE_BYTES = 128_000
OPEN_METEO_ENDPOINT = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_MODEL_FAMILY = "CAMS Global / ECMWF weather models"


class ArchivedAirQualityProvider(BaseAirQualityProvider):
    """Normalize a fixed archived model forecast through the live provider parser.

    The adapter accepts no caller-controlled file path over HTTP. The path is
    injectable only for tests. Archive timestamps and source metadata replace
    parse-time timestamps so identical input files produce identical records.
    """

    def __init__(
        self,
        locality_id: str,
        historical_date: date,
        station_name: str,
        archive_path: Path | str = DEFAULT_ARCHIVE_PATH,
    ) -> None:
        self.locality_id = locality_id
        self.historical_date = historical_date
        self.station_name = station_name
        self.archive_path = Path(archive_path)
        self._normalizer = OpenMeteoAirQualityAdapter(timeout_seconds=5, max_retries=0)

    @property
    def provider_identity(self) -> str:
        return "Open-Meteo archived replay"

    @property
    def default_provenance(self) -> ProvenanceLabel:
        return ProvenanceLabel.FORECAST

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Archive contains duplicate JSON fields.")
            result[key] = value
        return result

    def _read_entry(self) -> tuple[dict, datetime, dict]:
        if not self.archive_path.is_file():
            raise FileNotFoundError
        if self.archive_path.stat().st_size > MAX_ARCHIVE_BYTES:
            raise ValueError("Archive exceeds the configured size limit.")
        archive = json.loads(
            self.archive_path.read_text(encoding="utf-8"),
            object_pairs_hook=self._reject_duplicate_keys,
        )
        if not isinstance(archive, dict):
            raise ValueError("Archive root must be an object.")
        entry = archive.get(self.locality_id)
        if not isinstance(entry, dict):
            raise KeyError("Archive locality is unavailable.")
        locality = entry.get("locality")
        provenance = entry.get("provenance")
        response = entry.get("response")
        if not isinstance(locality, dict) or not isinstance(provenance, dict) or not isinstance(response, dict):
            raise ValueError("Archive record is incomplete.")
        if locality.get("id") != self.locality_id or locality.get("cpcb_station_name") != self.station_name:
            raise ValueError("Archive locality or mapped station does not match the request.")
        if (provenance.get("source") != "Open-Meteo Air Quality API"
                or provenance.get("label") != "Modelled"
                or provenance.get("model") != OPEN_METEO_MODEL_FAMILY
                or provenance.get("endpoint") != OPEN_METEO_ENDPOINT):
            raise ValueError("Archive provider provenance is unsupported.")
        if response.get("timezone") != "Asia/Kolkata" or response.get("utc_offset_seconds") != 19800:
            raise ValueError("Archive timestamps do not match the recorded Asia/Kolkata offset.")
        retrieved_at = provenance.get("retrieved_at_utc")
        if not isinstance(retrieved_at, str):
            raise ValueError("Archive retrieval timestamp is missing.")
        retrieval_time = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
        if retrieval_time.tzinfo is None or retrieval_time.utcoffset() is None:
            raise ValueError("Archive retrieval timestamp must include a timezone.")
        return response, retrieval_time, locality

    @staticmethod
    def _failure(
        code: ProviderUnavailableReason,
        message: str,
        retrieval_timestamp: str | None = None,
    ) -> ProviderResponse:
        return ProviderResponse(
            success=False,
            error_code=code,
            error_message=message,
            provider_identity="Open-Meteo archived replay",
            retrieval_timestamp=retrieval_timestamp or datetime.now(timezone.utc).isoformat(),
        )

    async def get_current_observation(
        self,
        locality_id: Optional[str] = None,
        station_id: Optional[str] = None,
        coordinates: Optional[GeoCoordinates] = None,
    ) -> ProviderResponse[NormalizedObservation]:
        del station_id
        try:
            response, retrieved_at, locality = self._read_entry()
            if locality_id is not None and locality_id != self.locality_id:
                raise KeyError("Archive locality is unavailable.")
            coordinates = coordinates or GeoCoordinates(
                latitude=locality["lat"], longitude=locality["lon"],
            )
            observation = self._normalizer.parse_current_response(response, coordinates)
            observation = NormalizedObservation.model_validate(observation.model_dump(mode="python") | {
                "locality_id": self.locality_id,
                "retrieval_timestamp": retrieved_at.isoformat(),
                "data_quality_status": "archived replay; schema validated; modelled; not live",
            })
            observed_local_date = datetime.fromisoformat(
                observation.observation_timestamp.replace("Z", "+00:00"),
            ).date()
            if observed_local_date != self.historical_date:
                return self._failure(
                    ProviderUnavailableReason.STATION_NOT_FOUND,
                    "No archived modelled observation exists for the requested historical date.",
                    retrieved_at.isoformat(),
                )
            return ProviderResponse(
                success=True,
                data=observation,
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieved_at.isoformat(),
            )
        except FileNotFoundError:
            return self._failure(ProviderUnavailableReason.PROVIDER_ERROR, "The replay archive is unavailable.")
        except (OSError, json.JSONDecodeError, ValueError, TypeError, KeyError, ValidationError):
            return self._failure(ProviderUnavailableReason.MALFORMED_PAYLOAD, "The replay archive failed validation.")

    async def get_hourly_forecast(
        self,
        coordinates: GeoCoordinates,
        hours: int = 24,
    ) -> ProviderResponse[NormalizedForecast]:
        if hours != 24:
            return self._failure(
                ProviderUnavailableReason.PROVIDER_ERROR,
                "Historical replay supports a fixed 24-hour local-date window.",
            )
        try:
            response, retrieved_at, _ = self._read_entry()
            normalized = self._normalizer.parse_forecast_response(
                response, coordinates, as_of=retrieved_at,
            )
            selected = [
                item for item in normalized.intervals
                if datetime.fromisoformat(item.timestamp.replace("Z", "+00:00"))
                .date() == self.historical_date
            ]
            if not selected:
                return self._failure(
                    ProviderUnavailableReason.STATION_NOT_FOUND,
                    "No archived forecast intervals exist for the requested historical date.",
                    retrieved_at.isoformat(),
                )
            forecast = NormalizedForecast.model_validate(normalized.model_dump(mode="python") | {
                "retrieval_timestamp": retrieved_at.isoformat(),
                "intervals": [item.model_dump(mode="python") for item in selected],
                "data_quality_status": "archived replay; schema validated; model forecast; not live",
                "is_live": False,
                "is_archived_fixture": True,
            })
            return ProviderResponse(
                success=True,
                data=forecast,
                provider_identity=self.provider_identity,
                retrieval_timestamp=retrieved_at.isoformat(),
            )
        except FileNotFoundError:
            return self._failure(ProviderUnavailableReason.PROVIDER_ERROR, "The replay archive is unavailable.")
        except (OSError, json.JSONDecodeError, ValueError, TypeError, KeyError, ValidationError):
            return self._failure(ProviderUnavailableReason.MALFORMED_PAYLOAD, "The replay archive failed validation.")

    async def health_check(self) -> ProviderResponse[dict]:
        try:
            self._read_entry()
            return ProviderResponse(
                success=True,
                data={"archive_available": True, "is_live": False},
                provider_identity=self.provider_identity,
                retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
            )
        except FileNotFoundError:
            return self._failure(ProviderUnavailableReason.PROVIDER_ERROR, "The replay archive is unavailable.")
        except (OSError, json.JSONDecodeError, ValueError, TypeError, KeyError, ValidationError):
            return self._failure(ProviderUnavailableReason.MALFORMED_PAYLOAD, "The replay archive failed validation.")
