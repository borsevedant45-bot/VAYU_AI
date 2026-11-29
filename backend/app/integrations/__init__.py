"""
VAYU Air Quality Integrations Package
Provider-independent air-quality interfaces, adapters, and safe caching.
"""

from backend.app.integrations.base import BaseAirQualityProvider
from backend.app.integrations.cache import SafeAirQualityCache
from backend.app.integrations.cpcb import CpcbAirQualityAdapter
from backend.app.integrations.open_meteo import OpenMeteoAirQualityAdapter
from backend.app.integrations.openaq import OpenAqAirQualityAdapter
from backend.app.integrations.service import AirQualityService

__all__ = [
    "BaseAirQualityProvider",
    "SafeAirQualityCache",
    "CpcbAirQualityAdapter",
    "OpenMeteoAirQualityAdapter",
    "OpenAqAirQualityAdapter",
    "AirQualityService",
]
