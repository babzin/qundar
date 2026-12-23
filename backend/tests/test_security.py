import asyncio
import unittest

from app.core.security import InMemorySlidingWindowLimiter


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


if __name__ == "__main__":
    unittest.main()
