from typing import Literal

from pydantic import BaseModel, Field

from app.models.evidence import EvidenceIntelligenceReport
from app.models.investigation import InputKind
from app.models.sources import SourceRetrievalResult


VerdictLabel = Literal[
    "supported",
    "mostly_supported",
    "misleading",
    "unsupported",
    "contradicted",
    "insufficient_evidence",
    "outdated",
]


class VerdictAssessment(BaseModel):
    verdict: VerdictLabel
    summary: str = Field(min_length=1, max_length=700)
    explanation: str = Field(min_length=1, max_length=1800)
    limitations: list[str] = Field(default_factory=list, max_length=15)


class ClaimVerdictResult(BaseModel):
    claim: str
    verdict: VerdictLabel
    summary: str
    explanation: str
    supporting_source_ids: list[str] = Field(default_factory=list, max_length=10)
    contradicting_source_ids: list[str] = Field(default_factory=list, max_length=10)
    context_source_ids: list[str] = Field(default_factory=list, max_length=10)
    limitations: list[str] = Field(default_factory=list, max_length=30)
    evidence: EvidenceIntelligenceReport


class QuestionAnswerAssessment(BaseModel):
    answer: str = Field(min_length=1, max_length=1800)
    source_ids: list[str] = Field(default_factory=list, max_length=10)
    limitations: list[str] = Field(default_factory=list, max_length=15)


class QuestionAnswerResult(BaseModel):
    status: Literal["answered", "insufficient_evidence"]
    answer: str
    source_ids: list[str] = Field(default_factory=list, max_length=10)
    limitations: list[str] = Field(default_factory=list, max_length=20)


class SubmittedSourceSummary(BaseModel):
    url: str
    final_url: str | None = None
    title: str | None = None
    publisher: str | None = None
    platform: str
    retrieval_status: Literal["retrieved", "inaccessible"]
    extraction_method: str | None = None
    content_sha256: str | None = None
    limitations: list[str] = Field(default_factory=list, max_length=20)


class InvestigationRunReport(BaseModel):
    input_kind: InputKind
    submitted_input: str = Field(max_length=20000)
    status: Literal["completed", "partial", "insufficient_evidence"]
    research_question: str | None = None
    answer: QuestionAnswerResult | None = None
    question_evidence: EvidenceIntelligenceReport | None = None
    submitted_source: SubmittedSourceSummary | None = None
    claim_results: list[ClaimVerdictResult] = Field(default_factory=list, max_length=10)
    limitations: list[str] = Field(default_factory=list, max_length=40)
