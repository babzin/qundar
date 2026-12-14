from typing import Literal

from pydantic import BaseModel, Field, field_validator


Verdict = Literal["supported", "contradicted", "mixed", "insufficient_evidence"]
EvidenceStance = Literal["supports", "contradicts", "context"]


class VerifyRequest(BaseModel):
    claim: str = Field(min_length=12, max_length=1000)

    @field_validator("claim")
    @classmethod
    def normalize_claim(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 12:
            raise ValueError("Claim must contain at least 12 non-whitespace characters.")
        return normalized


class EvidenceSource(BaseModel):
    title: str = Field(max_length=300)
    url: str
    snippet: str = Field(max_length=1500)
    published_date: str | None = None


class SourceAssessment(BaseModel):
    source_url: str
    stance: EvidenceStance
    rationale: str = Field(max_length=500)


class ModelAssessment(BaseModel):
    verdict: Verdict
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str = Field(min_length=1, max_length=1200)
    source_assessments: list[SourceAssessment] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class EvidenceResult(EvidenceSource):
    stance: EvidenceStance | None = None
    rationale: str | None = None


class VerifyResponse(BaseModel):
    claim: str
    verdict: Verdict
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    evidence: list[EvidenceResult]
    limitations: list[str]
    assessment_basis: Literal["search_snippets"] = "search_snippets"
