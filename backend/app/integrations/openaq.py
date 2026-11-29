"""OpenAQ supplementary adapter with an explicit contract-unavailable state.

Prompt 01 verified that v3 requires an API key and that the locations endpoint
returns 401 without one. It did not verify a latest-measurements payload or a
defensible mapping from VAYU station IDs to OpenAQ location/sensor IDs. Until
those are recorded and reviewed, querying and selecting an arbitrary location
would misrepresent the data, so this adapter deliberately abstains.
"""

from datetime import datetime, timezone
from typing import Optional

from backend.app.core.config import settings
from backend.app.integrations.base import BaseAirQualityProvider
from backend.app.schemas.air_quality import (
    NormalizedForecast,
    NormalizedObservation,
    ProviderResponse,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates, ProvenanceLabel

_SETTING_DEFAULT = object()


class OpenAqAirQualityAdapter(BaseAirQualityProvider):
    """OpenAQ v3 is unavailable until station and measurement matching is verified."""

    def __init__(self, api_key: Optional[str] = _SETTING_DEFAULT, timeout_seconds: float = 5.0):
        self.api_key = settings.OPENAQ_API_KEY if api_key is _SETTING_DEFAULT else api_key
        self.timeout_seconds = timeout_seconds

    @property
    def provider_identity(self) -> str:
        return "OpenAQ"

    @property
    def default_provenance(self) -> ProvenanceLabel:
        return ProvenanceLabel.OBSERVED

    def _unavailable(self, reason: ProviderUnavailableReason, message: str):
        return ProviderResponse(
            success=False,
            error_code=reason,
            error_message=message,
            provider_identity=self.provider_identity,
            retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
        )

    async def get_current_observation(
        self,
        locality_id: Optional[str] = None,
        station_id: Optional[str] = None,
        coordinates: Optional[GeoCoordinates] = None,
    ) -> ProviderResponse[NormalizedObservation]:
        if not self.api_key:
            return self._unavailable(
                ProviderUnavailableReason.AUTH_REQUIRED,
                "OpenAQ v3 requires OPENAQ_API_KEY; the verified Prompt 01 probe received HTTP 401 without credentials.",
            )
        return self._unavailable(
            ProviderUnavailableReason.PROVIDER_ERROR,
            "OpenAQ is not queried: Prompt 01 did not verify the measurements payload or a station/sensor match for this locality. No station data was selected.",
        )

    async def get_hourly_forecast(
        self, coordinates: GeoCoordinates, hours: int = 24
    ) -> ProviderResponse[NormalizedForecast]:
        return self._unavailable(
            ProviderUnavailableReason.PROVIDER_ERROR,
            "OpenAQ is an observation aggregator and does not provide the verified atmospheric forecast product used by this application.",
        )

    async def health_check(self) -> ProviderResponse[dict]:
        if not self.api_key:
            return self._unavailable(
                ProviderUnavailableReason.AUTH_REQUIRED,
                "OPENAQ_API_KEY is not configured.",
            )
        return self._unavailable(
            ProviderUnavailableReason.PROVIDER_ERROR,
            "Credentials are configured, but the station and measurements contract remains unverified.",
        )
