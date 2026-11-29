"""
VAYU Safe Air Quality In-Memory TTL Cache
Invariants:
- Preserves provider identity, source timestamp, retrieval timestamp, spatial resolution, and provenance.
- Stale/expired data must never appear fresh.
- Thread-safe and bounded in memory.
"""

import threading
import time
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, computed_field
from backend.app.schemas.common import ProvenanceLabel


class CacheEntry(BaseModel):
    key: str = Field(..., description="Unique cache lookup key")
    data: Any = Field(..., description="Cached payload (NormalizedObservation or NormalizedForecast)")
    provider: str = Field(..., description="Source provider identity")
    source_timestamp: str = Field(..., description="Observation/Forecast data timestamp from source")
    retrieval_timestamp: str = Field(..., description="UTC timestamp when data was fetched")
    spatial_resolution: str = Field(..., description="Spatial resolution disclosure of cached data")
    provenance: ProvenanceLabel = Field(..., description="Provenance label of data")
    created_at_epoch: float = Field(..., description="Local epoch seconds when entry was cached")
    ttl_seconds: float = Field(..., description="Time to live in seconds")
    expires_at_epoch: float = Field(..., description="Expiration epoch seconds")

    @computed_field
    @property
    def freshness_state(self) -> str:
        """Expose expiry state with the provenance fields when serialized."""
        return "stale" if self.is_expired() else "fresh"

    def is_expired(self, now_epoch: Optional[float] = None) -> bool:
        now = now_epoch if now_epoch is not None else time.time()
        return now >= self.expires_at_epoch

    def is_stale(self, max_age_seconds: float, now_epoch: Optional[float] = None) -> bool:
        now = now_epoch if now_epoch is not None else time.time()
        return (now - self.created_at_epoch) > max_age_seconds


class SafeAirQualityCache:
    """Thread-safe bounded in-memory cache for air quality data."""

    def __init__(self, max_entries: int = 200, default_ttl_seconds: float = 1800.0):
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = threading.Lock()
        self.max_entries = max_entries
        self.default_ttl_seconds = default_ttl_seconds

    def get(self, key: str, now_epoch: Optional[float] = None) -> Optional[CacheEntry]:
        """
        Retrieve entry if fresh. If expired, delete immediately and return None.
        Enforces invariant: Stale data never appears fresh.
        """
        now = now_epoch if now_epoch is not None else time.time()
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            if entry.is_expired(now):
                # Deterministic eviction of expired entry
                del self._cache[key]
                return None
            return entry

    def set(
        self,
        key: str,
        data: Any,
        provider: str,
        source_timestamp: str,
        retrieval_timestamp: str,
        spatial_resolution: str,
        provenance: ProvenanceLabel,
        ttl_seconds: Optional[float] = None,
        now_epoch: Optional[float] = None,
    ) -> CacheEntry:
        """Store or overwrite a cache entry with provenance and freshness tracking."""
        now = now_epoch if now_epoch is not None else time.time()
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl_seconds
        expires_at = now + ttl

        entry = CacheEntry(
            key=key,
            data=data,
            provider=provider,
            source_timestamp=source_timestamp,
            retrieval_timestamp=retrieval_timestamp,
            spatial_resolution=spatial_resolution,
            provenance=provenance,
            created_at_epoch=now,
            ttl_seconds=ttl,
            expires_at_epoch=expires_at,
        )

        with self._lock:
            # Enforce max entries bounded size
            if len(self._cache) >= self.max_entries and key not in self._cache:
                # Evict oldest entry
                oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k].created_at_epoch)
                del self._cache[oldest_key]
            self._cache[key] = entry

        return entry

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._cache.pop(key, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def size(self) -> int:
        with self._lock:
            return len(self._cache)
