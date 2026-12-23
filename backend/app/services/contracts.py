from typing import Protocol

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
