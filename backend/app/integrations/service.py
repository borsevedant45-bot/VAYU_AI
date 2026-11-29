"""
VAYU Unified Air Quality Service
Orchestrates the provider hierarchy established in DEC-010:
1. Primary: CPCB CAAQMS Station Observation (Observed)
2. Supplementary: OpenAQ Matching Station Observation (Observed)
3. Tertiary: CPCB Archived Reference Fixture (Archived Observed, when explicitly permitted)
4. Quaternary: Open-Meteo Current Condition (Modelled, when permitted)
5. Abstention: Explicit deterministic unavailable response

Invariants:
- Never disguise modelled numbers as station observations.
- Preserve original provider identity and spatial resolution through all fallbacks.
- Cache with TTL; stale data never appears fresh.
"""

from datetime import datetime, timezone
from typing import Dict, Optional, TypedDict

from backend.app.integrations.cache import SafeAirQualityCache
from backend.app.integrations.cpcb import CpcbAirQualityAdapter
from backend.app.integrations.open_meteo import OpenMeteoAirQualityAdapter
from backend.app.integrations.openaq import OpenAqAirQualityAdapter
from backend.app.schemas.air_quality import (
    NormalizedForecast,
    NormalizedObservation,
    ProviderResponse,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates


class LocalityRecord(TypedDict):
    """Provider-service view of a supported locality and its mapped station."""

    id: str
    name: str
    zone: str
    station_id: str
    station_name: str
    coordinates: GeoCoordinates


# Candidate Delhi Localities mapped to CAAQMS Monitoring Stations (from DEC-012)
DELHI_LOCALITIES: Dict[str, LocalityRecord] = {
    "loc_delhi_central": {
        "id": "loc_delhi_central",
        "name": "Connaught Place / Mandir Marg",
        "zone": "Central Delhi",
        "station_id": "site_0145",
        "station_name": "Mandir Marg, Delhi - CPCB",
        "coordinates": GeoCoordinates(latitude=28.63, longitude=77.20),
    },
    "loc_delhi_east": {
        "id": "loc_delhi_east",
        "name": "Anand Vihar",
        "zone": "East Delhi",
        "station_id": "site_0142",
        "station_name": "Anand Vihar, Delhi - DPCC",
        "coordinates": GeoCoordinates(latitude=28.65, longitude=77.31),
    },
    "loc_delhi_south": {
        "id": "loc_delhi_south",
        "name": "R K Puram",
        "zone": "South Delhi",
        "station_id": "site_0148",
        "station_name": "R K Puram, Delhi - DPCC",
        "coordinates": GeoCoordinates(latitude=28.56, longitude=77.18),
    },
    "loc_delhi_west": {
        "id": "loc_delhi_west",
        "name": "Punjabi Bagh",
        "zone": "West Delhi",
        "station_id": "site_0149",
        "station_name": "Punjabi Bagh, Delhi - DPCC",
        "coordinates": GeoCoordinates(latitude=28.67, longitude=77.12),
    },
    "loc_delhi_north": {
        "id": "loc_delhi_north",
        "name": "Jahangirpuri",
        "zone": "North Delhi",
        "station_id": "site_0152",
        "station_name": "Jahangirpuri, Delhi - DPCC",
        "coordinates": GeoCoordinates(latitude=28.73, longitude=77.17),
    },
}


class AirQualityService:
    """Unified service orchestrating air quality observation and forecast providers."""

    def __init__(
        self,
        cpcb_adapter: Optional[CpcbAirQualityAdapter] = None,
        openaq_adapter: Optional[OpenAqAirQualityAdapter] = None,
        open_meteo_adapter: Optional[OpenMeteoAirQualityAdapter] = None,
        cache: Optional[SafeAirQualityCache] = None,
    ):
        self.cpcb = cpcb_adapter or CpcbAirQualityAdapter()
        self.openaq = openaq_adapter or OpenAqAirQualityAdapter()
        self.open_meteo = open_meteo_adapter or OpenMeteoAirQualityAdapter()
        self.cache = cache or SafeAirQualityCache()

    def get_locality(self, locality_id: str) -> Optional[LocalityRecord]:
        return DELHI_LOCALITIES.get(locality_id)

    def list_localities(self) -> Dict[str, LocalityRecord]:
        return DELHI_LOCALITIES

    async def get_current_observation(
        self,
        locality_id: str,
        allow_fixture_fallback: bool = False,
        allow_modelled_fallback: bool = True,
    ) -> ProviderResponse[NormalizedObservation]:
        """
        Retrieve observation following the strict DEC-010 provider hierarchy.
        """
        locality = self.get_locality(locality_id)
        if not locality:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.STATION_NOT_FOUND,
                error_message=f"Unknown Delhi locality ID: '{locality_id}'",
                provider_identity="service",
                retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
            )

        station_id = locality["station_id"]
        coords: GeoCoordinates = locality["coordinates"]

        # Station sources are checked before cache so cached model output cannot
        # mask a newly available physical monitoring observation.
        cpcb_res = await self.cpcb.get_current_observation(
            locality_id=locality_id,
            station_id=station_id,
            coordinates=coords,
        )
        if cpcb_res.success and cpcb_res.data:
            return cpcb_res

        # Supplementary aggregator is kept separate from the CPCB station identity.
        openaq_res = await self.openaq.get_current_observation(
            locality_id=locality_id,
            station_id=station_id,
            coordinates=coords,
        )
        if openaq_res.success and openaq_res.data:
            return openaq_res

        # Archived reference data is returned only when explicitly permitted.
        if allow_fixture_fallback:
            fixture_res = self.cpcb.load_archived_fixture(
                station_id=station_id,
                locality_id=locality_id,
            )
            if fixture_res.success and fixture_res.data:
                # Do not cache archived fixtures into live cache
                return fixture_res

        # Cache only modelled context, after station and fixture precedence checks.
        if allow_modelled_fallback:
            cache_key = f"obs:modelled:{locality_id}"
            cached = self.cache.get(cache_key)
            if cached is not None and isinstance(cached.data, NormalizedObservation):
                return ProviderResponse(
                    success=True,
                    data=cached.data,
                    provider_identity=cached.provider,
                    retrieval_timestamp=cached.retrieval_timestamp,
                )

            modelled_res = await self.open_meteo.get_current_observation(
                locality_id=locality_id,
                station_id=station_id,
                coordinates=coords,
            )
            if modelled_res.success and modelled_res.data:
                self.cache.set(
                    key=cache_key,
                    data=modelled_res.data,
                    provider=modelled_res.data.provider,
                    source_timestamp=modelled_res.data.observation_timestamp,
                    retrieval_timestamp=modelled_res.data.retrieval_timestamp,
                    spatial_resolution=modelled_res.data.spatial_resolution,
                    provenance=modelled_res.data.provenance,
                    ttl_seconds=max(
                        1.0,
                        min(
                            1800.0,
                            self.open_meteo.MAX_CURRENT_AGE_SECONDS
                            - max(
                                0.0,
                                (datetime.now(timezone.utc) - datetime.fromisoformat(
                                    modelled_res.data.observation_timestamp
                                )).total_seconds(),
                            ),
                        ),
                    ),
                )
                return modelled_res

        # 6. Deterministic Abstention
        terminal_failure = modelled_res if allow_modelled_fallback else openaq_res
        if terminal_failure.success:
            terminal_failure = openaq_res
        return ProviderResponse(
            success=False,
            error_code=terminal_failure.error_code or ProviderUnavailableReason.PROVIDER_ERROR,
            error_message=(
                f"No reliable air quality observation is available for '{locality['name']}'. "
                f"CPCB: {cpcb_res.error_code}; OpenAQ: {openaq_res.error_code}; "
                f"Open-Meteo: {modelled_res.error_code if allow_modelled_fallback else 'not requested'}."
            ),
            provider_identity="unified",
            retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
        )

    async def get_hourly_forecast(
        self,
        locality_id: str,
        hours: int = 24,
    ) -> ProviderResponse[NormalizedForecast]:
        """Fetch hourly forecast from Open-Meteo for locality."""
        locality = self.get_locality(locality_id)
        if not locality:
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.STATION_NOT_FOUND,
                error_message=f"Unknown Delhi locality ID: '{locality_id}'",
                provider_identity="service",
                retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
            )

        coords: GeoCoordinates = locality["coordinates"]
        cache_key = f"forecast:{locality_id}:{hours}"

        cached = self.cache.get(cache_key)
        if cached is not None and isinstance(cached.data, NormalizedForecast):
            return ProviderResponse(
                success=True,
                data=cached.data,
                provider_identity=cached.provider,
                retrieval_timestamp=cached.retrieval_timestamp,
            )

        res = await self.open_meteo.get_hourly_forecast(coordinates=coords, hours=hours)
        if res.success and res.data:
            first_interval = datetime.fromisoformat(res.data.intervals[0].timestamp)
            until_first_interval = (first_interval - datetime.now(timezone.utc)).total_seconds()
            if until_first_interval > 0:
                self.cache.set(
                    key=cache_key,
                    data=res.data,
                    provider=res.data.provider,
                    source_timestamp=res.data.intervals[0].timestamp,
                    retrieval_timestamp=res.data.retrieval_timestamp,
                    spatial_resolution=res.data.spatial_resolution,
                    provenance=res.data.intervals[0].provenance,
                    # Refresh as soon as the first cached interval becomes historical.
                    ttl_seconds=min(3600.0, until_first_interval),
                )
        return res
