from typing import Protocol

from app.models.investigation import ClaimExtractionResult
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
