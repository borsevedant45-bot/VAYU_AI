"""Process-local claim and receipt identity registries shared across the pipeline."""

from __future__ import annotations

import hashlib
import json
import threading
from collections import OrderedDict
from datetime import date, datetime
from typing import Any, Sequence

from pydantic import ValidationError

from backend.app.schemas.claims import (
    ClaimValidationStatus,
    EvidenceReceipt,
    NumericalClaim,
)
from backend.app.services.claim_resources import CLAIMS_CONFIG_PATH, load_json_object


def _canonical_claim_payload(claim: NumericalClaim | dict[str, Any]) -> bytes:
    payload = claim.model_dump(mode="json") if isinstance(claim, NumericalClaim) else dict(claim)
    payload.pop("claim_id", None)
    payload.pop("validation_status", None)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _claim_id(payload: bytes) -> str:
    return "clm_" + hashlib.sha256(payload).hexdigest()[:24]


def receipt_id_for(payload: dict[str, Any]) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        default=lambda value: value.isoformat() if isinstance(value, (date, datetime)) else str(value),
    ).encode("utf-8")
    return "rcpt_" + hashlib.sha256(encoded).hexdigest()[:24]


class ClaimRegistry:
    """Bounded registry for backend-issued claims; arbitrary client writes are unsupported."""

    def __init__(self, max_entries: int | None = None) -> None:
        configuration = load_json_object(CLAIMS_CONFIG_PATH)
        capacity = int(configuration["claim_registry_capacity"]) if max_entries is None else max_entries
        if capacity <= 0:
            raise ValueError("claim registry capacity must be positive")
        self._capacity = capacity
        self._entries: OrderedDict[str, tuple[bytes, bool]] = OrderedDict()
        self._lock = threading.RLock()

    def register_issued(self, claim: NumericalClaim) -> NumericalClaim:
        """Assign a deterministic identifier and retain the unvalidated backend claim."""
        payload = _canonical_claim_payload(claim)
        issued = claim.model_copy(update={"claim_id": _claim_id(payload)})
        with self._lock:
            prior = self._entries.get(issued.claim_id)
            already_validated = prior is not None and prior[0] == payload and prior[1]
            self._entries[issued.claim_id] = (payload, already_validated)
            self._entries.move_to_end(issued.claim_id)
            self._evict_oldest()
        return issued

    def matches(self, claim: NumericalClaim) -> bool:
        with self._lock:
            entry = self._entries.get(claim.claim_id)
            if entry is None:
                return False
            self._entries.move_to_end(claim.claim_id)
            return entry[0] == _canonical_claim_payload(claim)

    def contains_id(self, claim_id: str) -> bool:
        with self._lock:
            return claim_id in self._entries

    def mark_validated(self, claims: Sequence[NumericalClaim]) -> None:
        """Atomically promote only unchanged, non-fixture claims returned by validation."""
        if any(claim.is_fixture or claim.validation_status is not ClaimValidationStatus.VALIDATED
               for claim in claims):
            raise ValueError("only independently validated non-fixture claims may be promoted")
        with self._lock:
            entries: list[tuple[str, bytes]] = []
            for claim in claims:
                prior = self._entries.get(claim.claim_id)
                if prior is None or prior[0] != _canonical_claim_payload(claim):
                    raise ValueError("validated claim does not match an issued registry entry")
                entries.append((claim.claim_id, prior[0]))
            for claim_id, payload in entries:
                self._entries[claim_id] = (payload, True)
                self._entries.move_to_end(claim_id)

    def get_validated(self, claim_id: str) -> NumericalClaim | None:
        """Return only approved claims; fixture, pending, and absent IDs stay hidden."""
        with self._lock:
            entry = self._entries.get(claim_id)
            if entry is None or not entry[1]:
                return None
            self._entries.move_to_end(claim_id)
            try:
                claim_data = json.loads(entry[0])
                claim_data["claim_id"] = claim_id
                claim_data["validation_status"] = ClaimValidationStatus.VALIDATED.value
                claim = NumericalClaim.model_validate(claim_data)
            except (json.JSONDecodeError, ValidationError):
                return None
            return None if claim.is_fixture else claim

    def _evict_oldest(self) -> None:
        while len(self._entries) > self._capacity:
            self._entries.popitem(last=False)


class ReceiptRegistry:
    """Bounded lookup containing only receipts returned by the validation pipeline."""

    def __init__(self, max_entries: int | None = None) -> None:
        configuration = load_json_object(CLAIMS_CONFIG_PATH)
        capacity = int(configuration["claim_registry_capacity"]) if max_entries is None else max_entries
        if capacity <= 0:
            raise ValueError("receipt registry capacity must be positive")
        self._capacity = capacity
        self._entries: OrderedDict[str, EvidenceReceipt] = OrderedDict()
        self._lock = threading.RLock()

    def register_validated(self, receipt: EvidenceReceipt) -> None:
        self.register_validated_batch([receipt])

    def register_validated_batch(self, receipts: Sequence[EvidenceReceipt]) -> None:
        """Register a validation result's receipts only after checking the entire batch."""
        if any(receipt.validation_status is not ClaimValidationStatus.VALIDATED
               for receipt in receipts):
            raise ValueError("only validated receipts may be registered")
        with self._lock:
            for receipt in receipts:
                self._entries[receipt.receipt_id] = receipt
                self._entries.move_to_end(receipt.receipt_id)
            while len(self._entries) > self._capacity:
                self._entries.popitem(last=False)

    def get_validated(self, receipt_id: str) -> EvidenceReceipt | None:
        with self._lock:
            receipt = self._entries.get(receipt_id)
            if receipt is None:
                return None
            self._entries.move_to_end(receipt_id)
            return receipt


claim_registry = ClaimRegistry()
receipt_registry = ReceiptRegistry()
