from urllib.parse import urlsplit

import httpx
from pydantic import ValidationError

from app.models.schemas import EvidenceSource


class SearchProviderError(Exception):
    """Raised when the search provider cannot return usable results."""


class SerperSearchClient:
    ENDPOINT = "https://google.serper.dev/search"
    MAX_RESULTS = 10

    def __init__(
        self,
        api_key: str,
        timeout_seconds: float = 12.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def search(self, claim: str, limit: int = 5) -> list[EvidenceSource]:
        result_limit = min(max(limit, 1), self.MAX_RESULTS)
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    self.ENDPOINT,
                    headers={
                        "X-API-KEY": self.api_key,
                        "Content-Type": "application/json",
                    },
                    json={"q": claim, "num": result_limit},
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SearchProviderError("Search provider request failed.") from exc

        if not isinstance(payload, dict):
            raise SearchProviderError("Search provider returned an invalid response.")

        organic_results = payload.get("organic", [])
        if not isinstance(organic_results, list):
            return []

        sources: list[EvidenceSource] = []
        for item in organic_results[:result_limit]:
            if not isinstance(item, dict):
                continue

            url = item.get("link")
            title = item.get("title")
            snippet = item.get("snippet", "")
            published_date = item.get("date")

            if not isinstance(url, str) or not isinstance(title, str):
                continue
            if not isinstance(snippet, str):
                snippet = ""
            if not isinstance(published_date, str):
                published_date = None

            try:
                parsed = urlsplit(url)
            except ValueError:
                continue
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                continue
            if parsed.username or parsed.password:
                continue

            try:
                sources.append(
                    EvidenceSource(
                        title=title[:300],
                        url=url,
                        snippet=snippet[:1500],
                        published_date=published_date,
                    )
                )
            except ValidationError:
                continue

        return sources
