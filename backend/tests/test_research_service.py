import unittest

from app.models.schemas import EvidenceSource
from app.models.sources import SourceRetrievalResult
from app.services.research_service import ResearchService


class FakeSearchProvider:
    async def search(self, claim: str, limit: int = 5):
        return [
            EvidenceSource(
                title=f"Source {index}",
                url=f"https://publisher{index}.example/story",
                snippet=f"Snippet {index}",
            )
            for index in range(limit)
        ]


class FakeRetriever:
    def __init__(self, inaccessible=False):
        self.urls = []
        self.inaccessible = inaccessible

    async def fetch(self, url: str):
        self.urls.append(url)
        if self.inaccessible:
            return SourceRetrievalResult(
                url=url,
                retrieved_at="2026-12-23T00:00:00+00:00",
                retrieval_status="inaccessible",
                error_code="access_restricted",
                limitations=["Source access is restricted."],
            )
        return SourceRetrievalResult(
            url=url,
            final_url=url,
            title="Retrieved source",
            publisher="Publisher",
            retrieved_at="2026-12-23T00:00:00+00:00",
            retrieval_status="retrieved",
            extraction_method="plain_text",
            text="Full source text.",
            content_sha256="a" * 64,
        )


class ResearchServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_reports_inaccessible_sources_without_claiming_they_were_read(self) -> None:
        retriever = FakeRetriever(inaccessible=True)
        service = ResearchService(
            search_provider=FakeSearchProvider(),
            source_retriever=retriever,
        )

        result = await service.search_and_retrieve("A research question", limit=1)

        self.assertEqual(result.sources[0].retrieval.retrieval_status, "inaccessible")
        self.assertEqual(result.sources[0].retrieval.text, "")
        self.assertTrue(any("inaccessible" in item for item in result.limitations))

    async def test_searches_and_retrieves_bounded_candidates(self) -> None:
        retriever = FakeRetriever()
        service = ResearchService(
            search_provider=FakeSearchProvider(),
            source_retriever=retriever,
            max_concurrent_fetches=2,
        )

        result = await service.search_and_retrieve("A research question", limit=3)

        self.assertEqual(len(result.sources), 3)
        self.assertEqual(len(retriever.urls), 3)
        self.assertTrue(
            all(item.retrieval.retrieval_status == "retrieved" for item in result.sources)
        )


if __name__ == "__main__":
    unittest.main()
