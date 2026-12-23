from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.sources import ResearchedSource


EvidenceStance = Literal["supports", "contradicts", "context", "unrelated"]
SourceRole = Literal["primary", "secondary", "opinion", "unknown"]
EvidenceRelevance = Literal["high", "medium", "low", "none"]
MethodologyStatus = Literal["documented", "not_applicable", "unclear"]
AssessmentStatus = Literal[
    "assessed",
    "duplicate",
    "unassessed_inaccessible",
    "unassessed_no_content",
    "unassessed_no_verifiable_excerpt",
    "provider_error",
]
SourceRelationshipType = Literal[
    "exact_duplicate",
    "near_duplicate",
    "same_canonical_url",
]


class EvidenceAnalysisRequest(BaseModel):
    claim: str = Field(min_length=8, max_length=2000)
    sources: list[ResearchedSource] = Field(min_length=1, max_length=10)

    @field_validator("claim")
    @classmethod
    def normalize_claim(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 8:
            raise ValueError("Claim must contain at least 8 non-whitespace characters.")
        return normalized

    @model_validator(mode="after")
    def bound_source_text(self):
        total_chars = 0
        for source in self.sources:
            source_chars = len(source.retrieval.text)
            if source_chars > 100000:
                raise ValueError("Each source must be limited to 100000 characters.")
            total_chars += source_chars
        if total_chars > 500000:
            raise ValueError("Combined source text must be limited to 500000 characters.")
        return self


class EvidencePassage(BaseModel):
    quote: str = Field(min_length=8, max_length=1000)
    explanation: str = Field(min_length=1, max_length=500)


class ModelEvidenceAssessment(BaseModel):
    stance: EvidenceStance
    source_role: SourceRole = "unknown"
    relevance: EvidenceRelevance
    methodology: MethodologyStatus = "unclear"
    rationale: str = Field(min_length=1, max_length=700)
    evidence_passages: list[EvidencePassage] = Field(default_factory=list, max_length=5)
    limitations: list[str] = Field(default_factory=list, max_length=10)


class SourceRelationship(BaseModel):
    source_ids: list[str] = Field(min_length=2, max_length=2)
    relationship: SourceRelationshipType
    content_similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    basis: str = Field(min_length=1, max_length=300)


class EvidenceSourceResult(BaseModel):
    source_id: str
    url: str
    title: str
    publisher: str | None = None
    published_at: str | None = None
    age_days: int | None = None
    platform: str
    retrieval_status: Literal["retrieved", "inaccessible"]
    extraction_method: str | None = None
    content_group_id: str
    duplicate_of: str | None = None
    assessment_status: AssessmentStatus
    stance: EvidenceStance | None = None
    source_role: SourceRole | None = None
    relevance: EvidenceRelevance | None = None
    methodology: MethodologyStatus | None = None
    rationale: str | None = None
    evidence_passages: list[EvidencePassage] = Field(default_factory=list, max_length=5)
    limitations: list[str] = Field(default_factory=list, max_length=20)


class EvidenceIntelligenceReport(BaseModel):
    claim: str
    sources: list[EvidenceSourceResult]
    relationships: list[SourceRelationship]
    distinct_content_groups: int = Field(ge=0)
    source_independence: Literal["not_established"] = "not_established"
    limitations: list[str] = Field(default_factory=list, max_length=30)
