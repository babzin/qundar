import asyncio
from datetime import datetime, timezone

from app.models.sources import (
    ResearchSearchResponse,
    ResearchedSource,
    SourceRetrievalResult,
)
from app.services.contracts import SearchProvider
from app.services.source_retriever import SafeSourceRetriever, detect_source_platform


class ResearchService:
    def __init__(
        self,
        search_provider: SearchProvider,
        source_retriever: SafeSourceRetriever,
        max_concurrent_fetches: int = 3,
    ) -> None:
        self.search_provider = search_provider
        self.source_retriever = source_retriever
        self.max_concurrent_fetches = min(max(max_concurrent_fetches, 1), 5)

    async def search_and_retrieve(
        self, query: str, limit: int = 5
    ) -> ResearchSearchResponse:
        candidates = await self.search_provider.search(query, limit=limit)
        semaphore = asyncio.Semaphore(self.max_concurrent_fetches)

        async def retrieve(candidate):
            async with semaphore:
                result = await self.source_retriever.fetch(candidate.url)
            return ResearchedSource(
                search_title=candidate.title,
                search_url=candidate.url,
                search_snippet=candidate.snippet,
                search_published_date=candidate.published_date,
                retrieval=result,
            )

        results = await asyncio.gather(
            *(retrieve(candidate) for candidate in candidates),
            return_exceptions=True,
        )

        sources = []
        limitations = []
        for index, result in enumerate(results):
            if isinstance(result, Exception):
                candidate = candidates[index]
                sources.append(
                    ResearchedSource(
                        search_title=candidate.title,
                        search_url=candidate.url,
                        search_snippet=candidate.snippet,
                        search_published_date=candidate.published_date,
                        retrieval=SourceRetrievalResult(
                            url=candidate.url,
                            retrieved_at=datetime.now(timezone.utc).isoformat(),
                            platform=detect_source_platform(candidate.url),
                            retrieval_status="inaccessible",
                            error_code="retrieval_failed",
                            limitations=[
                                "The source could not be retrieved; only the search-result snippet is available."
                            ],
                        ),
                    )
                )
                limitations.append(
                    "At least one search result could not be retrieved in full."
                )
            else:
                sources.append(result)
                if result.retrieval.retrieval_status != "retrieved":
                    limitations.append(
                        "At least one search result was inaccessible or did not expose readable content."
                    )

        return ResearchSearchResponse(
            query=query,
            sources=sources,
            limitations=list(dict.fromkeys(limitations)),
        )
