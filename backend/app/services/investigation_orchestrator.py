import asyncio

from app.models.evidence import EvidenceIntelligenceReport
from app.models.investigation import InvestigationInputRequest
from app.models.reasoning import (
    ClaimVerdictResult,
    InvestigationRunReport,
    QuestionAnswerResult,
    SubmittedSourceSummary,
)
from app.services.contracts import ClaimExtractionProvider
from app.services.evidence_intelligence import EvidenceIntelligenceService
from app.services.input_preparation import InputPreparationService
from app.services.question_answerer import QuestionAnswerService
from app.services.research_service import ResearchService
from app.services.source_retriever import SafeSourceRetriever
from app.services.verdict_reasoner import VerdictReasoningService


class InvestigationOrchestrator:
    def __init__(
        self,
        input_preparer: InputPreparationService,
        claim_extractor: ClaimExtractionProvider,
        source_retriever: SafeSourceRetriever,
        research_service: ResearchService,
        evidence_service: EvidenceIntelligenceService,
        verdict_service: VerdictReasoningService,
        question_answer_service: QuestionAnswerService,
        max_claims: int = 5,
        max_sources_per_claim: int = 5,
        max_total_sources: int = 15,
    ) -> None:
        self.input_preparer = input_preparer
        self.claim_extractor = claim_extractor
        self.source_retriever = source_retriever
        self.research_service = research_service
        self.evidence_service = evidence_service
        self.verdict_service = verdict_service
        self.question_answer_service = question_answer_service
        self.max_claims = min(max(max_claims, 1), 10)
        self.max_sources_per_claim = min(max(max_sources_per_claim, 1), 10)
        self.max_total_sources = min(max(max_total_sources, 1), 50)

    @staticmethod
    def _submitted_source_summary(source) -> SubmittedSourceSummary:
        return SubmittedSourceSummary(
            url=source.url,
            final_url=source.final_url,
            title=source.title,
            publisher=source.publisher,
            platform=source.platform,
            retrieval_status=source.retrieval_status,
            extraction_method=source.extraction_method,
            content_sha256=source.content_sha256,
            limitations=source.limitations,
        )

    @staticmethod
    def _empty_evidence(claim: str, limitation: str) -> EvidenceIntelligenceReport:
        return EvidenceIntelligenceReport(
            claim=claim,
            sources=[],
            relationships=[],
            distinct_content_groups=0,
            limitations=[limitation],
        )

    async def run(
        self, request: InvestigationInputRequest
    ) -> InvestigationRunReport:
        prepared = await self.input_preparer.prepare(request)
        limitations = list(prepared.limitations)
        submitted_source = None
        claims = prepared.claims

        if prepared.input_kind == "url":
            retrieved = await self.source_retriever.fetch(prepared.normalized_input)
            submitted_source = self._submitted_source_summary(retrieved)
            limitations.extend(retrieved.limitations)
            if retrieved.retrieval_status != "retrieved" or not retrieved.text:
                return InvestigationRunReport(
                    input_kind="url",
                    submitted_input=prepared.submitted_input,
                    status="insufficient_evidence",
                    submitted_source=submitted_source,
                    limitations=list(
                        dict.fromkeys(
                            limitations
                            + ["The submitted link did not expose enough accessible text to extract claims."]
                        )
                    )[:40],
                )
            extraction = await self.claim_extractor.extract(
                retrieved.text,
                max_claims=self.max_claims,
            )
            claims = extraction.claims
            limitations.extend(extraction.limitations)
            if retrieved.extraction_method == "metadata_only":
                limitations.append(
                    "Claims were extracted from page metadata only, not the full article or post."
                )

        if prepared.input_kind == "search" and prepared.research_question:
            research = await self.research_service.search_and_retrieve(
                prepared.research_question,
                limit=min(self.max_sources_per_claim, self.max_total_sources),
            )
            limitations.extend(research.limitations)
            evidence = await self.evidence_service.analyze(
                prepared.research_question,
                research.sources,
            )
            answer = await self.question_answer_service.answer(
                prepared.research_question,
                evidence,
            )
            limitations.extend(answer.limitations)
            return InvestigationRunReport(
                input_kind="search",
                submitted_input=prepared.submitted_input,
                status=(
                    "completed"
                    if answer.status == "answered"
                    else "insufficient_evidence"
                ),
                research_question=prepared.research_question,
                answer=answer,
                question_evidence=evidence,
                limitations=list(dict.fromkeys(limitations))[:40],
            )

        if not claims:
            return InvestigationRunReport(
                input_kind=prepared.input_kind,
                submitted_input=prepared.submitted_input,
                status="insufficient_evidence",
                submitted_source=submitted_source,
                limitations=list(
                    dict.fromkeys(
                        limitations
                        + ["No checkable factual claims could be extracted from the submitted material."]
                    )
                )[:40],
            )

        claim_results: list[ClaimVerdictResult] = []
        remaining_sources = self.max_total_sources

        for claim in claims[: self.max_claims]:
            if claim.checkability == "not_checkable":
                evidence = self._empty_evidence(
                    claim.text,
                    "This statement is not an objectively verifiable factual claim.",
                )
                result = ClaimVerdictResult(
                    claim=claim.text,
                    verdict="insufficient_evidence",
                    summary="This statement cannot be verified as a factual claim.",
                    explanation="It appears to express an opinion, preference or other non-checkable statement.",
                    limitations=evidence.limitations,
                    evidence=evidence,
                )
                claim_results.append(result)
                continue

            if remaining_sources <= 0:
                evidence = self._empty_evidence(
                    claim.text,
                    "The investigation reached its configured source budget before this claim could be researched.",
                )
                claim_results.append(
                    await self.verdict_service.reason(claim.text, evidence)
                )
                continue

            source_limit = min(self.max_sources_per_claim, remaining_sources)
            research = await self.research_service.search_and_retrieve(
                claim.text,
                limit=source_limit,
            )
            remaining_sources -= len(research.sources)
            limitations.extend(research.limitations)
            evidence = await self.evidence_service.analyze(
                claim.text,
                research.sources,
            )
            result = await self.verdict_service.reason(claim.text, evidence)
            if claim.checkability == "ambiguous":
                result.limitations.append(
                    "The extracted statement may need clarification to verify its exact meaning."
                )
                result.limitations = list(dict.fromkeys(result.limitations))[:30]
            claim_results.append(result)
            limitations.extend(result.limitations)

        verdicts = [result.verdict for result in claim_results]
        insufficient_count = verdicts.count("insufficient_evidence")
        if insufficient_count == len(verdicts):
            status = "insufficient_evidence"
        elif insufficient_count:
            status = "partial"
        else:
            status = "completed"

        return InvestigationRunReport(
            input_kind=prepared.input_kind,
            submitted_input=prepared.submitted_input,
            status=status,
            submitted_source=submitted_source,
            claim_results=claim_results,
            limitations=list(dict.fromkeys(limitations))[:40],
        )
