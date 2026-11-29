"""Small process-local request guard for expensive guest planning requests."""

from collections import defaultdict, deque
import threading
import time

from fastapi import HTTPException, Request


_WINDOW_SECONDS = 60.0
_PLAN_REQUESTS_PER_WINDOW = 6
_MAX_CLIENT_KEYS = 2048
_requests: dict[str, deque[float]] = defaultdict(deque)
_lock = threading.Lock()


def enforce_plan_request_limit(request: Request) -> None:
    """Limit provider-backed plan generation without persisting client identifiers."""
    client_key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with _lock:
        if client_key not in _requests and len(_requests) >= _MAX_CLIENT_KEYS:
            # Bound memory under distributed or spoofed source-address traffic.
            oldest = min(_requests, key=lambda key: _requests[key][0] if _requests[key] else now)
            _requests.pop(oldest, None)
        attempts = _requests[client_key]
        while attempts and now - attempts[0] >= _WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= _PLAN_REQUESTS_PER_WINDOW:
            raise HTTPException(
                status_code=429,
                detail={"code": "PLAN_RATE_LIMITED", "message": "Planning is temporarily rate limited."},
                headers={"Retry-After": str(max(1, int(_WINDOW_SECONDS - (now - attempts[0]))))},
            )
        attempts.append(now)
