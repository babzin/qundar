import asyncio
import unittest
from unittest.mock import patch

from types import SimpleNamespace

from fastapi import HTTPException

from app.core.security import (
    InMemorySlidingWindowLimiter,
    RequestBodySizeLimitMiddleware,
    acquire_investigation_slot,
)


class SlidingWindowLimiterTests(unittest.IsolatedAsyncioTestCase):
    async def test_allows_limit_then_returns_retry_after(self):
        limiter = InMemorySlidingWindowLimiter(max_keys=100)
        first = await limiter.check("client", limit=2, window_seconds=60)
        second = await limiter.check("client", limit=2, window_seconds=60)
        third = await limiter.check("client", limit=2, window_seconds=60)

        self.assertTrue(first.allowed)
        self.assertEqual(first.remaining, 1)
        self.assertTrue(second.allowed)
        self.assertEqual(second.remaining, 0)
        self.assertFalse(third.allowed)
        self.assertGreaterEqual(third.retry_after, 1)

    async def test_windows_expire_old_requests(self):
        limiter = InMemorySlidingWindowLimiter(max_keys=100)
        await limiter.check("client", limit=1, window_seconds=0.01)
        await asyncio.sleep(0.02)

        decision = await limiter.check("client", limit=1, window_seconds=0.01)

        self.assertTrue(decision.allowed)

    async def test_clients_have_separate_buckets(self):
        limiter = InMemorySlidingWindowLimiter(max_keys=100)
        await limiter.check("first", limit=1, window_seconds=60)

        decision = await limiter.check("second", limit=1, window_seconds=60)

        self.assertTrue(decision.allowed)

    async def test_capacity_fails_closed_for_new_keys(self):
        limiter = InMemorySlidingWindowLimiter(max_keys=1)
        first = await limiter.check("first", limit=2, window_seconds=60)
        second = await limiter.check("second", limit=2, window_seconds=60)

        self.assertTrue(first.allowed)
        self.assertFalse(second.allowed)

    async def test_investigation_slot_is_released_after_request(self):
        semaphore = asyncio.Semaphore(1)
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(investigation_semaphore=semaphore)
            )
        )
        dependency = acquire_investigation_slot(request)

        await anext(dependency)
        self.assertEqual(semaphore._value, 0)
        await dependency.aclose()
        self.assertEqual(semaphore._value, 1)

    async def test_streamed_request_body_limit_stops_oversized_payload(self):
        messages = iter([
            {"type": "http.request", "body": b"a" * 700, "more_body": True},
            {"type": "http.request", "body": b"b" * 400, "more_body": False},
        ])

        async def receive():
            return next(messages)

        async def send(_message):
            return None

        async def downstream(_scope, downstream_receive, _send):
            await downstream_receive()
            await downstream_receive()

        middleware = RequestBodySizeLimitMiddleware(downstream, max_bytes=1024)
        scope = {"type": "http", "method": "POST"}

        with self.assertRaises(HTTPException) as raised:
            await middleware(scope, receive, send)

        self.assertEqual(raised.exception.status_code, 413)

    async def test_saturated_investigation_capacity_returns_503(self):
        semaphore = asyncio.Semaphore(0)
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(investigation_semaphore=semaphore)
            )
        )
        dependency = acquire_investigation_slot(request)

        async def force_timeout(awaitable, **_kwargs):
            awaitable.close()
            raise TimeoutError

        with patch("app.core.security.asyncio.wait_for", new=force_timeout):
            with self.assertRaises(HTTPException) as raised:
                await anext(dependency)

        self.assertEqual(raised.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
