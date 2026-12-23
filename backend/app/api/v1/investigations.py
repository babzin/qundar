from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings
from app.models.investigation import (
    InvestigationInputRequest,
    PreparedInvestigation,
)
from app.services.claim_extractor import (
    AnthropicClaimExtractor,
    ClaimExtractionProviderError,
)
from app.services.input_preparation import InputPreparationService

router = APIRouter()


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
