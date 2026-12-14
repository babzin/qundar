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


if __name__ == "__main__":
    unittest.main()
