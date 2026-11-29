"""
VAYU Base Air Quality Provider Interface
Enforces provider-independent contract for physical observations and forecast projections.
"""

from abc import ABC, abstractmethod
from typing import Optional
from backend.app.schemas.air_quality import (
    NormalizedForecast,
    NormalizedObservation,
    ProviderResponse,
)
from backend.app.schemas.common import GeoCoordinates, ProvenanceLabel


class BaseAirQualityProvider(ABC):
    """Abstract interface that all air quality provider adapters must satisfy."""

    @property
    @abstractmethod
    def provider_identity(self) -> str:
        """Unique identifier for provider (e.g. 'Open-Meteo', 'CPCB', 'OpenAQ')."""
        pass

    @property
    @abstractmethod
    def default_provenance(self) -> ProvenanceLabel:
        """Default provenance label emitted by this provider."""
        pass

    @abstractmethod
    async def get_current_observation(
        self,
        locality_id: Optional[str] = None,
        station_id: Optional[str] = None,
        coordinates: Optional[GeoCoordinates] = None,
    ) -> ProviderResponse[NormalizedObservation]:
        """Fetch current air quality observation."""
        pass

    @abstractmethod
    async def get_hourly_forecast(
        self,
        coordinates: GeoCoordinates,
        hours: int = 24,
    ) -> ProviderResponse[NormalizedForecast]:
        """Fetch hourly air quality forecast projection."""
        pass

    @abstractmethod
    async def health_check(self) -> ProviderResponse[dict]:
        """Perform provider connectivity / configuration health check."""
        pass
