"""Read-only lookup for claims that passed the backend validation boundary."""

from fastapi import APIRouter, HTTPException

from backend.app.schemas.api import ClaimLookupResponse, ReceiptLookupResponse
from backend.app.services.claim_registry import claim_registry, receipt_registry


router = APIRouter(prefix="/claims", tags=["Claims"])
receipt_router = APIRouter(prefix="/receipts", tags=["Evidence receipts"])


@router.get("/{claim_id}", response_model=ClaimLookupResponse)
def get_validated_claim(claim_id: str) -> ClaimLookupResponse:
    """Expose only validated, non-fixture claims from the process registry."""
    claim = claim_registry.get_validated(claim_id)
    if claim is None:
        # Avoid exposing whether a guessed ID was ever issued or was later evicted.
        raise HTTPException(status_code=404, detail={
            "code": "CLAIM_NOT_FOUND",
            "message": "No validated numerical claim is available for this identifier.",
        })
    return ClaimLookupResponse(claim=claim)


@receipt_router.get("/{receipt_id}", response_model=ReceiptLookupResponse)
def get_validated_receipt(receipt_id: str) -> ReceiptLookupResponse:
    """Return only a receipt registered after independent plan validation."""
    receipt = receipt_registry.get_validated(receipt_id)
    if receipt is None:
        raise HTTPException(404, detail={
            "code": "RECEIPT_NOT_FOUND",
            "message": "No validated evidence receipt is available for this identifier.",
        })
    return ReceiptLookupResponse(receipt=receipt)
