import logging

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings
from app.core.security import acquire_investigation_slot, enforce_rate_limit
from app.models.schemas import VerifyRequest, VerifyResponse
from app.services.llm_client import AnthropicAssessor, AssessmentProviderError
from app.services.logic_engine import VerificationService
from app.services.serper_client import SearchProviderError, SerperSearchClient

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(enforce_rate_limit), Depends(acquire_investigation_slot)])


def get_verification_service() -> VerificationService:
    settings = get_settings()
    if not (
        settings.serper_api_key
        and settings.anthropic_api_key
        and settings.anthropic_model
    ):
        raise HTTPException(
            status_code=503,
            detail="Verification providers are not configured.",
        )

    return VerificationService(
        search_client=SerperSearchClient(
            settings.serper_api_key,
            timeout_seconds=settings.provider_timeout_seconds,
        ),
        assessor=AnthropicAssessor(
            settings.anthropic_api_key,
            settings.anthropic_model,
            timeout_seconds=max(settings.provider_timeout_seconds, 10.0),
        ),
        search_limit=settings.max_sources_per_claim,
    )


@router.post("/verify", response_model=VerifyResponse)
async def verify_claim(
    request: VerifyRequest,
    service: VerificationService = Depends(get_verification_service),
) -> VerifyResponse:
    try:
        return await service.verify(request.claim)
    except (SearchProviderError, AssessmentProviderError):
        logger.exception("Claim verification provider request failed.")
        raise HTTPException(
            status_code=502,
            detail="A verification provider failed. Please try again later.",
        ) from None
