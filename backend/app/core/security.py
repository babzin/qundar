import asyncio
import math
import time
from collections import OrderedDict, deque
from dataclasses import dataclass
from typing import AsyncIterator

from fastapi import HTTPException, Request

from app.core.config import get_settings


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int
    reset_after: int


class InMemorySlidingWindowLimiter:
    """Bounded, process-local sliding-window limiter for a single API worker."""

    def __init__(self, max_keys: int = 10000) -> None:
        self.max_keys = max(1, max_keys)
        self._entries: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = asyncio.Lock()

    def _prune_key(self, key: str, now: float, window_seconds: float) -> None:
        queue = self._entries.get(key)
        if queue is None:
            return
        while queue and now - queue[0] >= window_seconds:
            queue.popleft()
        if not queue:
            self._entries.pop(key, None)

    def _prune_expired(self, now: float, window_seconds: float) -> None:
        for key in list(self._entries.keys()):
            self._prune_key(key, now, window_seconds)

    async def check(
        self,
        key: str,
        limit: int,
        window_seconds: float = 60,
    ) -> RateLimitDecision:
        limit = max(1, limit)
        window_seconds = max(0.001, float(window_seconds))
        now = time.monotonic()

        async with self._lock:
            self._prune_key(key, now, window_seconds)
            queue = self._entries.get(key)

            if queue is None:
                if len(self._entries) >= self.max_keys:
                    self._prune_expired(now, window_seconds)
                if len(self._entries) >= self.max_keys:
                    return RateLimitDecision(
                        allowed=False,
                        limit=limit,
                        remaining=0,
                        retry_after=math.ceil(window_seconds),
                        reset_after=math.ceil(window_seconds),
                    )
                queue = deque()
                self._entries[key] = queue

            self._entries.move_to_end(key)

            if len(queue) >= limit:
                retry_after = max(
                    1,
                    math.ceil(window_seconds - (now - queue[0])),
                )
                return RateLimitDecision(
                    allowed=False,
                    limit=limit,
                    remaining=0,
                    retry_after=retry_after,
                    reset_after=retry_after,
                )

            queue.append(now)
            reset_after = max(
                1,
                math.ceil(window_seconds - (now - queue[0])),
            )
            return RateLimitDecision(
                allowed=True,
                limit=limit,
                remaining=max(0, limit - len(queue)),
                retry_after=0,
                reset_after=reset_after,
            )


async def enforce_rate_limit(request: Request) -> None:
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return

    client_host = request.client.host if request.client else "unknown"
    path = request.url.path
    limit = (
        settings.rate_limit_investigations_per_minute
        if path.endswith("/investigations/run")
        else settings.rate_limit_requests_per_minute
    )
    limiter: InMemorySlidingWindowLimiter = request.app.state.rate_limiter
    global_decision = await limiter.check(
        key=f"{client_host}:all-expensive-api",
        limit=settings.rate_limit_requests_per_minute,
        window_seconds=settings.rate_limit_window_seconds,
    )
    decisions = [global_decision]
    if global_decision.allowed and path.endswith("/investigations/run"):
        decisions.append(
            await limiter.check(
                key=f"{client_host}:investigations",
                limit=settings.rate_limit_investigations_per_minute,
                window_seconds=settings.rate_limit_window_seconds,
            )
        )

    allowed = all(item.allowed for item in decisions)
    effective_limit = min(item.limit for item in decisions)
    remaining = min(item.remaining for item in decisions)
    reset_after = max(item.reset_after for item in decisions)
    retry_after = max(item.retry_after for item in decisions)
    headers = {
        "RateLimit-Limit": str(effective_limit),
        "RateLimit-Remaining": str(remaining),
        "RateLimit-Reset": str(reset_after),
    }
    request.state.rate_limit_headers = headers

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please wait before trying again.",
            headers={
                **headers,
                "Retry-After": str(retry_after),
            },
        )


async def acquire_investigation_slot(request: Request) -> AsyncIterator[None]:
    semaphore: asyncio.Semaphore = request.app.state.investigation_semaphore
    try:
        await asyncio.wait_for(semaphore.acquire(), timeout=2.0)
    except TimeoutError:
        raise HTTPException(
            status_code=503,
            detail="Qundar is handling its current investigation capacity. Please retry shortly.",
            headers={"Retry-After": "2"},
        ) from None

    try:
        yield
    finally:
        semaphore.release()


class RequestBodySizeLimitMiddleware:
    """Count streamed request bytes without buffering or consuming the body twice."""

    def __init__(self, app, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max(1024, max_bytes)

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http" or scope.get("method") not in {
            "POST",
            "PUT",
            "PATCH",
        }:
            await self.app(scope, receive, send)
            return

        total = 0

        async def limited_receive():
            nonlocal total
            message = await receive()
            if message.get("type") == "http.request":
                total += len(message.get("body", b""))
                if total > self.max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail="The request body exceeds the configured size limit.",
                    )
            return message

        await self.app(scope, limited_receive, send)
