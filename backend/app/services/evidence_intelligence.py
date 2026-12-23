import asyncio
from datetime import date, datetime, timezone

from app.models.evidence import (
    EvidenceIntelligenceReport,
    EvidenceSourceResult,
    ModelEvidenceAssessment,
)
from app.models.sources import ResearchedSource
from app.services.content_deduplicator import ContentDeduplicator
from app.services.contracts import EvidenceAssessmentProvider


class EvidenceIntelligenceService:
    def __init__(
        self,
        assessor: EvidenceAssessmentProvider,
        deduplicator: ContentDeduplicator | None = None,
        max_concurrent_assessments: int = 3,
        max_source_chars: int = 12000,
    ) -> None:
        self.assessor = assessor
        self.deduplicator = deduplicator or ContentDeduplicator()
        self.max_concurrent_assessments = min(max(max_concurrent_assessments, 1), 5)
        self.max_source_chars = min(max(max_source_chars, 1000), 20000)

    @staticmethod
    def _age_days(published_at: str | None, retrieved_at: str) -> int | None:
        if not published_at:
            return None
        try:
            published = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
            retrieved = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
            if retrieved.tzinfo is None:
                retrieved = retrieved.replace(tzinfo=timezone.utc)
            return (retrieved.date() - published.date()).days
        except (ValueError, TypeError):
            try:
                published_date = date.fromisoformat(published_at[:10])
                retrieved_date = datetime.fromisoformat(
                    retrieved_at.replace("Z", "+00:00")
                ).date()
                return (retrieved_date - published_date).days
            except (ValueError, TypeError):
                return None

    @staticmethod
    def _source_id(source: ResearchedSource) -> str:
        return ContentDeduplicator.source_id(source)

    @staticmethod
    def _base_result(
        source: ResearchedSource,
        source_id: str,
        content_group_id: str,
        duplicate_of: str | None,
        status: str,
        age_days: int | None,
        limitations: list[str] | None = None,
    ) -> EvidenceSourceResult:
        retrieval = source.retrieval
        return EvidenceSourceResult(
            source_id=source_id,
            url=retrieval.final_url or source.search_url,
            title=retrieval.title or source.search_title,
            publisher=retrieval.publisher,
            published_at=retrieval.published_at or source.search_published_date,
            age_days=age_days,
            platform=retrieval.platform,
            retrieval_status=retrieval.retrieval_status,
            extraction_method=retrieval.extraction_method,
            content_group_id=content_group_id,
            duplicate_of=duplicate_of,
            assessment_status=status,
            limitations=list(limitations or []),
        )

    async def analyze(
        self, claim: str, sources: list[ResearchedSource]
    ) -> EvidenceIntelligenceReport:
        deduplication = self.deduplicator.cluster(sources)
        source_results: list[EvidenceSourceResult | None] = [None] * len(sources)
        assessable: list[tuple[int, ResearchedSource, str]] = []
        limitations: list[str] = []

        for index, source in enumerate(sources):
            source_id = deduplication.source_ids[index]
            retrieval = source.retrieval
            age_days = self._age_days(
                retrieval.published_at or source.search_published_date,
                retrieval.retrieved_at,
            )
            duplicate_of = deduplication.duplicate_of.get(source_id)
            group_id = deduplication.content_group_ids[source_id]

            if retrieval.retrieval_status != "retrieved":
                source_results[index] = self._base_result(
                    source,
                    source_id,
                    group_id,
                    duplicate_of,
                    "unassessed_inaccessible",
                    age_days,
                    retrieval.limitations
                    + ["No full source text was available for evidence assessment."],
                )
                limitations.append(
                    "One or more sources were inaccessible and could not be assessed."
                )
            elif not retrieval.text:
                source_results[index] = self._base_result(
                    source,
                    source_id,
                    group_id,
                    duplicate_of,
                    "unassessed_no_content",
                    age_days,
                    ["The source did not contain extractable text."],
                )
                limitations.append(
                    "One or more retrieved sources contained no assessable text."
                )
            elif duplicate_of:
                source_results[index] = self._base_result(
                    source,
                    source_id,
                    group_id,
                    duplicate_of,
                    "duplicate",
                    age_days,
                    ["This source repeats content already represented by another source; it is not counted as additional confirmation."],
                )
            else:
                assessable.append((index, source, source_id))

        semaphore = asyncio.Semaphore(self.max_concurrent_assessments)

        async def assess_one(index: int, source: ResearchedSource, source_id: str):
            retrieval = source.retrieval
            source_text = retrieval.text[: self.max_source_chars]
            async with semaphore:
                assessment = await self.assessor.assess_source(
                    claim=claim,
                    title=retrieval.title or source.search_title,
                    url=retrieval.final_url or source.search_url,
                    publisher=retrieval.publisher,
                    published_at=retrieval.published_at or source.search_published_date,
                    source_text=source_text,
                    extraction_method=retrieval.extraction_method,
                )
            return index, source, source_id, assessment, len(retrieval.text) > len(source_text)

        results = await asyncio.gather(
            *(assess_one(index, source, source_id) for index, source, source_id in assessable),
            return_exceptions=True,
        )

        for position, result in enumerate(results):
            index, source, source_id = assessable[position]
            retrieval = source.retrieval
            group_id = deduplication.content_group_ids[source_id]
            age_days = self._age_days(
                retrieval.published_at or source.search_published_date,
                retrieval.retrieved_at,
            )
            if isinstance(result, Exception):
                source_results[index] = self._base_result(
                    source,
                    source_id,
                    group_id,
                    None,
                    "provider_error",
                    age_days,
                    ["The source was retrieved, but its evidence assessment failed."],
                )
                limitations.append(
                    "One or more retrieved sources could not be assessed by the configured model."
                )
                continue

            _index, _source, _source_id, assessment, truncated = result
            valid_passages = [
                passage
                for passage in assessment.evidence_passages
                if passage.quote and passage.quote in retrieval.text[: self.max_source_chars]
            ]
            source_limitations = list(retrieval.limitations) + list(assessment.limitations)
            if truncated:
                source_limitations.append(
                    f"Only the first {self.max_source_chars} characters were supplied for assessment."
                )
            if retrieval.extraction_method == "metadata_only":
                source_limitations.append(
                    "Assessment is based on page metadata only, not the full post or article body."
                )
            if len(valid_passages) != len(assessment.evidence_passages):
                source_limitations.append(
                    "Model-generated passages that were not exact quotations from the retrieved text were discarded."
                )

            stance = assessment.stance
            assessment_status = "assessed"
            if assessment.relevance == "none" and stance != "unrelated":
                stance = "unrelated"
                valid_passages = []
                source_limitations.append(
                    "The assessor found this source irrelevant to the submitted claim."
                )
            if stance in {"supports", "contradicts", "context"} and not valid_passages:
                stance = None
                assessment_status = "unassessed_no_verifiable_excerpt"
                source_limitations.append(
                    "No exact source passage could be validated for the proposed evidence stance."
                )
                limitations.append(
                    "Some model assessments lacked a verifiable source passage and were not used as evidence."
                )

            source_results[index] = EvidenceSourceResult(
                source_id=source_id,
                url=retrieval.final_url or source.search_url,
                title=retrieval.title or source.search_title,
                publisher=retrieval.publisher,
                published_at=retrieval.published_at or source.search_published_date,
                age_days=age_days,
                platform=retrieval.platform,
                retrieval_status=retrieval.retrieval_status,
                extraction_method=retrieval.extraction_method,
                content_group_id=group_id,
                duplicate_of=None,
                assessment_status=assessment_status,
                stance=stance,
                source_role=assessment.source_role,
                relevance=assessment.relevance,
                methodology=assessment.methodology,
                rationale=assessment.rationale,
                evidence_passages=valid_passages,
                limitations=list(dict.fromkeys(source_limitations))[:20],
            )

        complete_sources = [item for item in source_results if item is not None]
        if len(complete_sources) != len(sources):
            limitations.append("Some source records could not be assembled into the report.")

        if any(
            source.retrieval.extraction_method == "metadata_only"
            for source in sources
            if source.retrieval.retrieval_status == "retrieved"
        ):
            limitations.append(
                "Metadata-only pages provide limited evidence and should not be treated as full source content."
            )

        retrieved_group_ids = {
            deduplication.content_group_ids[deduplication.source_ids[index]]
            for index, source in enumerate(sources)
            if source.retrieval.retrieval_status == "retrieved" and source.retrieval.text
        }
        distinct_groups = len(retrieved_group_ids)
        limitations.append(
            "Content similarity checks identify repeated material but do not establish independent ownership or reporting."
        )
        return EvidenceIntelligenceReport(
            claim=claim,
            sources=complete_sources,
            relationships=deduplication.relationships,
            distinct_content_groups=distinct_groups,
            source_independence="not_established",
            limitations=list(dict.fromkeys(limitations))[:30],
        )
