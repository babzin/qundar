import unittest

from fastapi.testclient import TestClient

from app.api.v1.sources import get_research_service, get_source_retriever
from app.main import app
from app.models.sources import SourceRetrievalResult


class FakeRetriever:
    async def fetch(self, url: str):
        return SourceRetrievalResult(
            url=url,
            final_url=url,
            title="Example article",
            publisher="Example publisher",
            retrieved_at="2026-12-23T00:00:00+00:00",
            retrieval_status="retrieved",
            extraction_method="plain_text",
            text="Retrieved article content.",
            content_sha256="b" * 64,
        )


class FakeResearchService:
    async def search_and_retrieve(self, query: str, limit: int = 5):
        from app.models.sources import ResearchSearchResponse

        return ResearchSearchResponse(query=query, sources=[], limitations=[])


class SourceApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        app.dependency_overrides[get_source_retriever] = lambda: FakeRetriever()
        app.dependency_overrides[get_research_service] = lambda: FakeResearchService()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_retrieves_submitted_url(self) -> None:
        response = self.client.post(
            "/api/v1/sources/retrieve",
            json={"url": "https://example.com/article"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["retrieval_status"], "retrieved")
        self.assertEqual(response.json()["title"], "Example article")

    def test_rejects_unsupported_url_scheme(self) -> None:
        response = self.client.post(
            "/api/v1/sources/retrieve",
            json={"url": "file:///etc/passwd"},
        )

        self.assertEqual(response.status_code, 422)

    def test_search_endpoint_returns_research_contract(self) -> None:
        response = self.client.post(
            "/api/v1/research/search",
            json={"query": "A sufficiently long research query", "limit": 3},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["query"], "A sufficiently long research query")
        self.assertEqual(response.json()["sources"], [])


if __name__ == "__main__":
    unittest.main()
