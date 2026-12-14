from urllib.parse import urlsplit

import httpx

from app.models.schemas import EvidenceSource


class SearchProviderError(Exception):
    """Raised when the search provider cannot return usable results."""


class SerperSearchClient:
    ENDPOINT = "https://google.serper.dev/search"

    def __init__(self, api_key: str, timeout_seconds: float = 12.0) -> None:
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    async def search(self, claim: str, limit: int = 5) -> list[EvidenceSource]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    self.ENDPOINT,
                    headers={
                        "X-API-KEY": self.api_key,
                        "Content-Type": "application/json",
                    },
                    json={"q": claim, "num": min(max(limit, 1), 10)},
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SearchProviderError("Search provider request failed.") from exc

        sources: list[EvidenceSource] = []
        for item in payload.get("organic", [])[:limit]:
            url = item.get("link")
            title = item.get("title")
            snippet = item.get("snippet", "")

            if not isinstance(url, str) or not isinstance(title, str):
                continue
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                continue
            if parsed.username or parsed.password:
                continue

            sources.append(
                EvidenceSource(
                    title=title[:300],
                    url=url,
                    snippet=snippet[:1500] if isinstance(snippet, str) else "",
                    published_date=item.get("date"),
                )
            )

        return sources
