from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings
from app.core.security import acquire_investigation_slot, enforce_rate_limit
from app.models.evidence import EvidenceAnalysisRequest, EvidenceIntelligenceReport
from app.services.evidence_assessor import AnthropicEvidenceAssessor
from app.services.evidence_intelligence import EvidenceIntelligenceService

router = APIRouter(dependencies=[Depends(enforce_rate_limit), Depends(acquire_investigation_slot)])


def get_evidence_intelligence_service() -> EvidenceIntelligenceService:
    settings = get_settings()
    if not (settings.anthropic_api_key and settings.anthropic_model):
        raise HTTPException(
            status_code=503,
            detail="The evidence assessment provider is not configured.",
        )
    assessor = AnthropicEvidenceAssessor(
        settings.anthropic_api_key,
        settings.anthropic_model,
        timeout_seconds=settings.provider_timeout_seconds,
    )
    return EvidenceIntelligenceService(
        assessor=assessor,
        max_concurrent_assessments=settings.max_concurrent_investigations,
    )


@router.post(
    "/evidence/analyze",
    response_model=EvidenceIntelligenceReport,
)
async def analyze_evidence(
    request: EvidenceAnalysisRequest,
    service: EvidenceIntelligenceService = Depends(
        get_evidence_intelligence_service
    ),
) -> EvidenceIntelligenceReport:
    settings = get_settings()
    if len(request.sources) > settings.max_sources_per_claim:
        raise HTTPException(
            status_code=413,
            detail="The investigation contains more sources than the configured limit.",
        )
    return await service.analyze(request.claim, request.sources)
