import unittest

import httpx

from app.services.serper_client import SerperSearchClient


class SerperSearchClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_filters_unsafe_and_malformed_result_urls(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "organic": [
                        {
                            "title": "Valid source",
                            "link": "https://example.com/article",
                            "snippet": "A useful snippet.",
                            "date": 2026,
                        },
                        {
                            "title": "Script URL",
                            "link": "javascript:alert(1)",
                            "snippet": "Must be ignored.",
                        },
                        {
                            "title": "Credential URL",
                            "link": "https://user:pass@example.com/private",
                            "snippet": "Must be ignored.",
                        },
                        {
                            "title": "Malformed URL",
                            "link": "https://[invalid",
                            "snippet": "Must be ignored.",
                        },
                        "not-an-object",
                    ]
                },
            )

        client = SerperSearchClient(
            "test-key",
            transport=httpx.MockTransport(handler),
        )

        results = await client.search("A test claim")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].url, "https://example.com/article")
        self.assertIsNone(results[0].published_date)

    async def test_result_limit_is_clamped_for_request_and_response(self) -> None:
        requested_counts: list[int] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requested_counts.append(request.read())
            import json

            requested_counts[-1] = json.loads(requested_counts[-1])["num"]
            return httpx.Response(
                200,
                json={
                    "organic": [
                        {
                            "title": f"Source {index}",
                            "link": f"https://publisher{index}.example/article",
                            "snippet": "A source snippet.",
                        }
                        for index in range(12)
                    ]
                },
            )

        negative_client = SerperSearchClient(
            "test-key",
            transport=httpx.MockTransport(handler),
        )
        negative_results = await negative_client.search("A test claim", limit=-5)

        self.assertEqual(requested_counts[-1], 1)
        self.assertEqual(len(negative_results), 1)

        oversized_client = SerperSearchClient(
            "test-key",
            transport=httpx.MockTransport(handler),
        )
        oversized_results = await oversized_client.search(
            "A test claim",
            limit=100,
        )

        self.assertEqual(requested_counts[-1], 10)
        self.assertEqual(len(oversized_results), 10)


if __name__ == "__main__":
    unittest.main()
