from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


InputType = Literal["auto", "search", "url", "text"]
InputKind = Literal["search", "url", "text"]
InputStatus = Literal["ready_for_research", "awaiting_source_retrieval"]
ClaimCheckability = Literal["checkable", "not_checkable", "ambiguous"]


class InvestigationInputRequest(BaseModel):
    input: str = Field(min_length=3, max_length=20000)
    input_type: InputType = "auto"

    @field_validator("input")
    @classmethod
    def normalize_input(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("Input must contain at least 3 non-whitespace characters.")
        return normalized

    @model_validator(mode="after")
    def validate_explicit_url(self):
        if self.input_type == "url":
            _validate_http_url(self.input)
        if self.input_type == "search" and _looks_like_url(self.input):
            raise ValueError("URL input must use the URL input type.")
        return self


class ExtractedClaim(BaseModel):
    text: str = Field(min_length=8, max_length=2000)
    context: str = Field(default="", max_length=2000)
    checkability: ClaimCheckability


class ClaimExtractionResult(BaseModel):
    claims: list[ExtractedClaim] = Field(default_factory=list, max_length=20)
    limitations: list[str] = Field(default_factory=list, max_length=20)


class PreparedInvestigation(BaseModel):
    input_kind: InputKind
    submitted_input: str = Field(max_length=20000)
    normalized_input: str = Field(max_length=20000)
    research_question: str | None = Field(default=None, max_length=2000)
    claims: list[ExtractedClaim] = Field(default_factory=list, max_length=20)
    status: InputStatus
    limitations: list[str] = Field(default_factory=list, max_length=20)


def _looks_like_url(value: str) -> bool:
    lowered = value.strip().lower()
    return lowered.startswith(("http://", "https://", "www."))


def _validate_http_url(value: str) -> str:
    from urllib.parse import urlsplit

    candidate = value.strip()
    if candidate.lower().startswith("www."):
        candidate = "https://" + candidate
    try:
        parsed = urlsplit(candidate)
        # Accessing port validates malformed and out-of-range ports.
        parsed.port
    except ValueError as exc:
        raise ValueError("The URL is malformed.") from exc

    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.fragment and not parsed.netloc
    ):
        raise ValueError("Only valid HTTP(S) URLs without embedded credentials are accepted.")
    return candidate
