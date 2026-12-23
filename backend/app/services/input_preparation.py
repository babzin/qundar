import re
from urllib.parse import urlsplit, urlunsplit

from app.models.investigation import (
    ExtractedClaim,
    InvestigationInputRequest,
    PreparedInvestigation,
)
from app.services.claim_extractor import AnthropicClaimExtractor


QUESTION_STARTERS = re.compile(
    r"^(who|what|when|where|why|how|is|are|am|was|were|do|does|did|can|could|"
    r"would|should|will|has|have|had)\b",
    re.IGNORECASE,
)


class InputPreparationService:
    def __init__(
        self,
        claim_extractor: AnthropicClaimExtractor | None = None,
        max_claims: int = 8,
        max_search_chars: int = 2000,
    ) -> None:
        self.claim_extractor = claim_extractor
        self.max_claims = min(max(max_claims, 1), 20)
        self.max_search_chars = min(max(max_search_chars, 3), 2000)

    @staticmethod
    def _normalise_url(value: str) -> str:
        candidate = value.strip()
        if candidate.lower().startswith("www."):
            candidate = "https://" + candidate
        parsed = urlsplit(candidate)
        scheme = parsed.scheme.lower()
        hostname = (parsed.hostname or "").lower()
        port = parsed.port
        if port and not ((scheme == "https" and port == 443) or (scheme == "http" and port == 80)):
            netloc = f"{hostname}:{port}"
        else:
            netloc = hostname
        if parsed.username or parsed.password:
            raise ValueError("URLs containing embedded credentials are not accepted.")
        return urlunsplit((scheme, netloc, parsed.path or "/", parsed.query, ""))

    @staticmethod
    def _is_question(value: str) -> bool:
        return value.endswith("?") or bool(QUESTION_STARTERS.match(value))

    async def prepare(
        self, request: InvestigationInputRequest
    ) -> PreparedInvestigation:
        raw = request.input
        kind = request.input_type

        if kind == "auto":
            kind = "url" if raw.lower().startswith(("http://", "https://", "www.")) else "search"

        if kind == "url":
            normalized_url = self._normalise_url(raw)
            return PreparedInvestigation(
                input_kind="url",
                submitted_input=raw,
                normalized_input=normalized_url,
                status="awaiting_source_retrieval",
                limitations=[
                    "The URL has been validated but its content has not yet been retrieved or inspected."
                ],
            )

        if kind == "search":
            if len(raw) > self.max_search_chars:
                raise ValueError(
                    f"Search input must be no longer than {self.max_search_chars} characters."
                )
            if self._is_question(raw):
                return PreparedInvestigation(
                    input_kind="search",
                    submitted_input=raw,
                    normalized_input=raw,
                    research_question=raw,
                    status="ready_for_research",
                )
            return PreparedInvestigation(
                input_kind="search",
                submitted_input=raw,
                normalized_input=raw,
                claims=[
                    ExtractedClaim(
                        text=raw,
                        context="",
                        checkability="ambiguous",
                    )
                ],
                status="ready_for_research",
                limitations=[
                    "The search statement is a candidate claim; its checkability will be assessed during research."
                ],
            )

        if self.claim_extractor is None:
            raise RuntimeError("Claim extraction provider is not configured.")

        extracted = await self.claim_extractor.extract(
            raw,
            max_claims=self.max_claims,
        )
        return PreparedInvestigation(
            input_kind="text",
            submitted_input=raw,
            normalized_input=raw,
            claims=extracted.claims,
            status="ready_for_research",
            limitations=extracted.limitations,
        )
