from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings
from app.core.security import acquire_investigation_slot, enforce_rate_limit
from app.models.sources import (
    ResearchSearchRequest,
    ResearchSearchResponse,
    SourceRetrievalRequest,
    SourceRetrievalResult,
)
from app.services.research_service import ResearchService
from app.services.serper_client import SearchProviderError, SerperSearchClient
from app.services.source_retriever import SafeSourceRetriever

router = APIRouter(dependencies=[Depends(enforce_rate_limit), Depends(acquire_investigation_slot)])


def get_source_retriever() -> SafeSourceRetriever:
    settings = get_settings()
    return SafeSourceRetriever(
        max_bytes=settings.max_source_bytes,
        max_redirects=settings.max_redirects,
        timeout_seconds=settings.provider_timeout_seconds,
    )


def get_research_service(
    retriever: SafeSourceRetriever = Depends(get_source_retriever),
) -> ResearchService:
    settings = get_settings()
    if not settings.serper_api_key:
        raise HTTPException(
            status_code=503,
            detail="The search provider is not configured.",
        )
    return ResearchService(
        search_provider=SerperSearchClient(
            settings.serper_api_key,
            timeout_seconds=settings.provider_timeout_seconds,
        ),
        source_retriever=retriever,
        max_concurrent_fetches=settings.max_concurrent_investigations,
    )


@router.post("/sources/retrieve", response_model=SourceRetrievalResult)
async def retrieve_source(
    request: SourceRetrievalRequest,
    retriever: SafeSourceRetriever = Depends(get_source_retriever),
) -> SourceRetrievalResult:
    return await retriever.fetch(request.url)


@router.post("/research/search", response_model=ResearchSearchResponse)
async def search_and_retrieve(
    request: ResearchSearchRequest,
    service: ResearchService = Depends(get_research_service),
) -> ResearchSearchResponse:
    settings = get_settings()
    if request.limit > settings.max_sources_per_claim:
        raise HTTPException(
            status_code=413,
            detail="The requested source count exceeds the configured per-claim limit.",
        )
    try:
        return await service.search_and_retrieve(
            request.query,
            limit=request.limit,
        )
    except SearchProviderError:
        raise HTTPException(
            status_code=502,
            detail="The search provider failed. Please try again later.",
        ) from None
