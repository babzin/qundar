from app.models.schemas import (
    EvidenceResult,
    ModelAssessment,
    VerifyResponse,
)
from app.services.llm_client import AnthropicAssessor
from app.services.serper_client import SerperSearchClient


class VerificationService:
    def __init__(
        self,
        search_client: SerperSearchClient,
        assessor: AnthropicAssessor,
    ) -> None:
        self.search_client = search_client
        self.assessor = assessor

    async def verify(self, claim: str) -> VerifyResponse:
        sources = await self.search_client.search(claim, limit=5)

        if not sources:
            return VerifyResponse(
                claim=claim,
                verdict="insufficient_evidence",
                confidence=0.0,
                summary="No usable search results were found for this claim.",
                evidence=[],
                limitations=[
                    "No source snippets were available to assess.",
                    "This result is not a determination that the claim is false.",
                ],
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

        if not assessments_by_url:
            return VerifyResponse(
                claim=claim,
                verdict="insufficient_evidence",
                confidence=0.0,
                summary=(
                    "The assessment did not provide verifiable references to the "
                    "retrieved sources, so no verdict is reported."
                ),
                evidence=evidence,
                limitations=limitations,
            )

        return VerifyResponse(
            claim=claim,
            verdict=assessment.verdict,
            confidence=assessment.confidence,
            summary=assessment.summary,
            evidence=evidence,
            limitations=limitations,
        )
