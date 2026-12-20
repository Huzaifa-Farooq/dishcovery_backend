import threading
import time
from collections import defaultdict

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class RequestLimiter:
    """
    Limits requests per key.
    This implementation is kept in memory, so limits reset on server restart
    and are not shared across multiple worker processes.
    """

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[int, int]:
        """Record a request and return (remaining, retry_after_seconds)."""
        with self._lock:
            now = time.monotonic()
            recent = [
                timestamp
                for timestamp in self._requests[key]
                if now - timestamp < self.window_seconds
            ]

            if len(recent) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - recent[0])) + 1)
                raise HTTPException(
                    status_code=429,
                    detail=f"Too many requests. Please try again in {retry_after} seconds.",
                    headers={"Retry-After": str(retry_after)},
                )

            recent.append(now)
            self._requests[key] = recent

            retry_after = max(
                0,
                int(self.window_seconds - (now - recent[0])) + 1,
            )
            return max(0, self.max_requests - len(recent)), retry_after


recipe_request_limiter = RequestLimiter(max_requests=30, window_seconds=60)


def client_key(request: Request) -> str:
    """Use the direct client IP as the user key until authentication is added."""
    return request.client.host if request.client else "unknown"


async def limit_api_requests(request: Request, call_next):
    """Apply the recipe request limit."""
    if not request.url.path.startswith("/api/"):
        return await call_next(request)

    try:
        remaining, reset_seconds = recipe_request_limiter.check(client_key(request))
    except HTTPException as exc:
        retry_after = exc.headers.get("Retry-After", "60") if exc.headers else "60"
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers={
                "Retry-After": retry_after,
                "X-RateLimit-Limit": str(recipe_request_limiter.max_requests),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": retry_after,
            },
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(recipe_request_limiter.max_requests)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(reset_seconds)
    return response
