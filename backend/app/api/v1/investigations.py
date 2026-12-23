import asyncio

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings
from app.core.security import acquire_investigation_slot, enforce_rate_limit
from app.models.investigation import (
    InvestigationInputRequest,
    PreparedInvestigation,
)
from app.models.reasoning import InvestigationRunReport
from app.services.claim_extractor import (
    AnthropicClaimExtractor,
    ClaimExtractionProviderError,
)
from app.services.input_preparation import InputPreparationService
from app.services.evidence_assessor import AnthropicEvidenceAssessor
from app.services.evidence_intelligence import EvidenceIntelligenceService
from app.services.investigation_orchestrator import InvestigationOrchestrator
from app.services.question_answerer import AnthropicQuestionAnswerer, QuestionAnswerService
from app.services.research_service import ResearchService
from app.services.serper_client import SearchProviderError, SerperSearchClient
from app.services.source_retriever import SafeSourceRetriever
from app.services.verdict_reasoner import AnthropicVerdictReasoner, VerdictReasoningService

router = APIRouter(dependencies=[Depends(enforce_rate_limit), Depends(acquire_investigation_slot)])


def get_claim_extractor() -> AnthropicClaimExtractor | None:
    settings = get_settings()
    if not (
        settings.anthropic_api_key
        and settings.anthropic_model
    ):
        return None
    return AnthropicClaimExtractor(
        settings.anthropic_api_key,
        settings.anthropic_model,
        timeout_seconds=settings.provider_timeout_seconds,
    )


def get_input_preparation_service(
    extractor: AnthropicClaimExtractor | None = Depends(get_claim_extractor),
) -> InputPreparationService:
    settings = get_settings()
    return InputPreparationService(
        claim_extractor=extractor,
        max_claims=settings.max_claims_per_investigation,
        max_search_chars=min(settings.max_input_chars, 2000),
    )


@router.post(
    "/investigations/prepare",
    response_model=PreparedInvestigation,
)
async def prepare_investigation(
    request: InvestigationInputRequest,
    service: InputPreparationService = Depends(get_input_preparation_service),
) -> PreparedInvestigation:
    settings = get_settings()
    if len(request.input) > settings.max_input_chars:
        raise HTTPException(
            status_code=413,
            detail="Submitted input exceeds the configured size limit.",
        )
    try:
        return await service.prepare(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Text claim extraction is not configured.",
        ) from None
    except ClaimExtractionProviderError:
        raise HTTPException(
            status_code=502,
            detail="Claim extraction failed. Please try again later.",
        ) from None


def get_investigation_orchestrator() -> InvestigationOrchestrator:
    settings = get_settings()
    if not settings.serper_api_key:
        raise HTTPException(
            status_code=503,
            detail="The search provider is not configured.",
        )
    if not (settings.anthropic_api_key and settings.anthropic_model):
        raise HTTPException(
            status_code=503,
            detail="The reasoning provider is not configured.",
        )

    claim_extractor = AnthropicClaimExtractor(
        settings.anthropic_api_key,
        settings.anthropic_model,
        timeout_seconds=settings.provider_timeout_seconds,
    )
    source_retriever = SafeSourceRetriever(
        max_bytes=settings.max_source_bytes,
        max_redirects=settings.max_redirects,
        timeout_seconds=settings.provider_timeout_seconds,
    )
    research_service = ResearchService(
        search_provider=SerperSearchClient(
            settings.serper_api_key,
            timeout_seconds=settings.provider_timeout_seconds,
        ),
        source_retriever=source_retriever,
        max_concurrent_fetches=settings.max_concurrent_investigations,
    )
    evidence_service = EvidenceIntelligenceService(
        assessor=AnthropicEvidenceAssessor(
            settings.anthropic_api_key,
            settings.anthropic_model,
            timeout_seconds=settings.provider_timeout_seconds,
        ),
        max_concurrent_assessments=settings.max_concurrent_investigations,
    )
    verdict_service = VerdictReasoningService(
        AnthropicVerdictReasoner(
            settings.anthropic_api_key,
            settings.anthropic_model,
            timeout_seconds=settings.provider_timeout_seconds,
        )
    )
    question_answer_service = QuestionAnswerService(
        AnthropicQuestionAnswerer(
            settings.anthropic_api_key,
            settings.anthropic_model,
            timeout_seconds=settings.provider_timeout_seconds,
        )
    )
    return InvestigationOrchestrator(
        input_preparer=InputPreparationService(
            claim_extractor=claim_extractor,
            max_claims=settings.max_claims_per_investigation,
            max_search_chars=min(settings.max_input_chars, 2000),
        ),
        claim_extractor=claim_extractor,
        source_retriever=source_retriever,
        research_service=research_service,
        evidence_service=evidence_service,
        verdict_service=verdict_service,
        question_answer_service=question_answer_service,
        max_claims=settings.max_claims_per_investigation,
        max_sources_per_claim=settings.max_sources_per_claim,
        max_total_sources=settings.max_total_sources_per_investigation,
    )


@router.post(
    "/investigations/run",
    response_model=InvestigationRunReport,
)
async def run_investigation(
    request: InvestigationInputRequest,
    orchestrator: InvestigationOrchestrator = Depends(
        get_investigation_orchestrator
    ),
) -> InvestigationRunReport:
    settings = get_settings()
    if len(request.input) > settings.max_input_chars:
        raise HTTPException(
            status_code=413,
            detail="Submitted input exceeds the configured size limit.",
        )
    try:
        async with asyncio.timeout(settings.request_timeout_seconds):
            return await orchestrator.run(request)
    except TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="The investigation exceeded its configured time limit.",
        ) from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except ClaimExtractionProviderError:
        raise HTTPException(
            status_code=502,
            detail="Claim extraction failed. Please try again later.",
        ) from None
    except SearchProviderError:
        raise HTTPException(
            status_code=502,
            detail="Search failed. Please try again later.",
        ) from None
