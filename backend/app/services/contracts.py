from typing import Protocol

from app.models.investigation import ClaimExtractionResult
from app.models.evidence import ModelEvidenceAssessment, EvidenceIntelligenceReport
from app.models.reasoning import VerdictAssessment, QuestionAnswerAssessment
from app.models.schemas import EvidenceSource, ModelAssessment


class SearchProvider(Protocol):
    async def search(
        self, claim: str, limit: int = 5
    ) -> list[EvidenceSource]:
        """Return bounded candidate sources for a claim."""


class AssessmentProvider(Protocol):
    async def assess(
        self, claim: str, sources: list[EvidenceSource]
    ) -> ModelAssessment:
        """Assess supplied evidence without inventing source references."""


class ClaimExtractionProvider(Protocol):
    async def extract(
        self, text: str, max_claims: int = 8
    ) -> ClaimExtractionResult:
        """Extract only claims that are present in the supplied text."""

class EvidenceAssessmentProvider(Protocol):
    async def assess_source(
        self,
        claim: str,
        title: str,
        url: str,
        publisher: str | None,
        published_at: str | None,
        source_text: str,
        extraction_method: str | None,
    ) -> ModelEvidenceAssessment:
        """Assess one retrieved source and quote only exact evidence passages."""

class VerdictReasoningProvider(Protocol):
    async def reason(
        self, claim: str, evidence: EvidenceIntelligenceReport
    ) -> VerdictAssessment:
        """Produce a conservative verdict from validated source evidence."""


class QuestionAnswerProvider(Protocol):
    async def answer(
        self, question: str, evidence: EvidenceIntelligenceReport
    ) -> QuestionAnswerAssessment:
        """Answer a question using only validated evidence passages."""
