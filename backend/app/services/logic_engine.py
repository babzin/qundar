from urllib.parse import urlsplit

from app.models.schemas import (
    EvidenceResult,
    ModelAssessment,
    VerifyResponse,
)
from app.services.contracts import AssessmentProvider, SearchProvider


class VerificationService:
    MIN_HOSTS_FOR_DIRECTIONAL_VERDICT = 2

    def __init__(
        self,
        search_client: SearchProvider,
        assessor: AssessmentProvider,
        search_limit: int = 5,
    ) -> None:
        self.search_client = search_client
        self.assessor = assessor
        self.search_limit = min(max(search_limit, 1), 10)

    @staticmethod
    def _host(url: str) -> str | None:
        try:
            host = urlsplit(url).hostname
        except ValueError:
            return None
        if not host:
            return None
        return host.lower().removeprefix("www.")

    @staticmethod
    def _insufficient_response(
        claim: str,
        evidence: list[EvidenceResult],
        limitations: list[str],
        summary: str,
    ) -> VerifyResponse:
        return VerifyResponse(
            claim=claim,
            verdict="insufficient_evidence",
            confidence=0.0,
            summary=summary,
            evidence=evidence,
            limitations=limitations,
        )

    async def verify(self, claim: str) -> VerifyResponse:
        sources = await self.search_client.search(claim, limit=self.search_limit)

        if not sources:
            return self._insufficient_response(
                claim=claim,
                evidence=[],
                limitations=[
                    "No source snippets were available to assess.",
                    "This result is not a determination that the claim is false.",
                ],
                summary="No usable search results were found for this claim.",
            )

        assessment: ModelAssessment = await self.assessor.assess(claim, sources)
        source_by_url = {source.url: source for source in sources}
        assessments_by_url = {
            item.source_url: item
            for item in assessment.source_assessments
            if item.source_url in source_by_url
        }

        evidence = [
            EvidenceResult(
                **source.model_dump(),
                stance=(
                    assessments_by_url[source.url].stance
                    if source.url in assessments_by_url
                    else None
                ),
                rationale=(
                    assessments_by_url[source.url].rationale
                    if source.url in assessments_by_url
                    else None
                ),
            )
            for source in sources
        ]

        limitations = list(assessment.limitations)
        limitations.append(
            "Assessment is based on search-result snippets, not full article text."
        )
        limitations.append(
            "Different hostnames are not proof of independent ownership or reporting."
        )

        if not assessments_by_url:
            limitations.append(
                "The model did not provide verifiable references to retrieved sources."
            )
            return self._insufficient_response(
                claim,
                evidence,
                limitations,
                "The assessment could not be tied to the retrieved sources, so no verdict is reported.",
            )

        hosts_by_stance: dict[str, set[str]] = {
            "supports": set(),
            "contradicts": set(),
            "context": set(),
        }
        for url, source_assessment in assessments_by_url.items():
            host = self._host(url)
            if host:
                hosts_by_stance[source_assessment.stance].add(host)

        total_assessed_hosts = set().union(*hosts_by_stance.values())
        directional_verdict = assessment.verdict in {"supported", "contradicted"}

        if directional_verdict:
            stance = (
                "supports" if assessment.verdict == "supported" else "contradicts"
            )
            if len(hosts_by_stance[stance]) < self.MIN_HOSTS_FOR_DIRECTIONAL_VERDICT:
                limitations.append(
                    "A directional verdict requires matching evidence from at least "
                    "two distinct source hostnames; that threshold was not met."
                )
                return self._insufficient_response(
                    claim,
                    evidence,
                    limitations,
                    "There is not enough source diversity to support a directional verdict.",
                )

        if assessment.verdict == "mixed":
            has_support = bool(hosts_by_stance["supports"])
            has_contradiction = bool(hosts_by_stance["contradicts"])
            if not (has_support and has_contradiction):
                limitations.append(
                    "A mixed verdict requires both supporting and contradicting "
                    "source assessments."
                )
                return self._insufficient_response(
                    claim,
                    evidence,
                    limitations,
                    "The evidence does not contain both supporting and contradicting sources.",
                )

        if len(total_assessed_hosts) < 2 and assessment.verdict != "insufficient_evidence":
            limitations.append(
                "The assessment did not include at least two distinct source hostnames."
            )
            return self._insufficient_response(
                claim,
                evidence,
                limitations,
                "The available sources are too limited to support a verdict.",
            )

        return VerifyResponse(
            claim=claim,
            verdict=assessment.verdict,
            confidence=assessment.confidence,
            summary=assessment.summary,
            evidence=evidence,
            limitations=limitations,
        )
