from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.models.investigation import validate_http_url


SourcePlatform = Literal["website", "x", "facebook", "instagram", "tiktok", "youtube"]


class SourceRetrievalRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return validate_http_url(value)


class SourceRetrievalResult(BaseModel):
    url: str
    final_url: str | None = None
    canonical_url: str | None = None
    title: str | None = None
    publisher: str | None = None
    published_at: str | None = None
    content_type: str | None = None
    http_status: int | None = None
    retrieved_at: str
    platform: SourcePlatform = "website"
    retrieval_status: Literal["retrieved", "inaccessible"]
    error_code: str | None = None
    extraction_method: Literal["html_text", "metadata_only", "plain_text"] | None = None
    text: str = Field(default="", max_length=100000)
    content_sha256: str | None = None
    limitations: list[str] = Field(default_factory=list, max_length=20)


class ResearchSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    limit: int = Field(default=5, ge=1, le=10)

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("Search query must contain at least 3 non-whitespace characters.")
        return normalized


class ResearchedSource(BaseModel):
    search_title: str
    search_url: str
    search_snippet: str = ""
    search_published_date: str | None = None
    retrieval: SourceRetrievalResult


class ResearchSearchResponse(BaseModel):
    query: str
    sources: list[ResearchedSource]
    limitations: list[str] = Field(default_factory=list, max_length=20)
