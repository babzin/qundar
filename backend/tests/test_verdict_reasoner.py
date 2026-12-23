import unittest

from app.models.evidence import (
    EvidenceIntelligenceReport,
    EvidencePassage,
    EvidenceSourceResult,
)
from app.models.reasoning import VerdictAssessment
from app.services.verdict_reasoner import VerdictReasoningService


def source(source_id, group, stance, role="secondary", age_days=100):
    return EvidenceSourceResult(
        source_id=source_id,
        url=f"https://{source_id}.example/report",
        title=f"Source {source_id}",
        publisher=f"Publisher {source_id}",
        published_at="2026-01-01",
        age_days=age_days,
        platform="website",
        retrieval_status="retrieved",
        extraction_method="plain_text",
        content_group_id=group,
        assessment_status="assessed",
        stance=stance,
        source_role=role,
        relevance="high",
        methodology="documented",
        rationale="The source contains relevant material.",
        evidence_passages=[
            EvidencePassage(
                quote="The source records a relevant factual finding.",
                explanation="This passage directly relates to the claim.",
            )
        ],
    )


def report(sources):
    return EvidenceIntelligenceReport(
        claim="The factual claim under investigation is accurate.",
        sources=sources,
        relationships=[],
        distinct_content_groups=len({item.content_group_id for item in sources}),
        source_independence="not_established",
        limitations=[],
    )


class FakeVerdictProvider:
    def __init__(self, verdict):
        self.verdict = verdict
        self.calls = 0

    async def reason(self, claim, evidence):
        self.calls += 1
        return VerdictAssessment(
            verdict=self.verdict,
            summary="A concise evidence summary.",
            explanation="The reviewed sources provide the stated evidence.",
            limitations=[],
        )


class VerdictReasoningTests(unittest.IsolatedAsyncioTestCase):
    async def test_supported_requires_multiple_content_groups_and_primary_source(self):
        evidence = report(
            [
                source("one", "group-1", "supports", role="primary"),
                source("two", "group-2", "supports"),
            ]
        )
        result = await VerdictReasoningService(
            FakeVerdictProvider("supported")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "supported")
        self.assertEqual(len(result.supporting_source_ids), 2)

    async def test_supported_is_downgraded_when_only_one_content_group_exists(self):
        evidence = report([source("one", "group-1", "supports", role="primary")])
        result = await VerdictReasoningService(
            FakeVerdictProvider("supported")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "insufficient_evidence")
        self.assertTrue(any("safeguards" in item for item in result.limitations))

    async def test_contextual_evidence_downgrades_supported_to_mostly_supported(self):
        evidence = report(
            [
                source("one", "group-1", "supports", role="primary"),
                source("two", "group-2", "supports"),
                source("three", "group-3", "context"),
            ]
        )
        result = await VerdictReasoningService(
            FakeVerdictProvider("supported")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "mostly_supported")

    async def test_misleading_requires_support_and_context_or_contradiction(self):
        evidence = report(
            [
                source("one", "group-1", "supports", role="primary"),
                source("two", "group-2", "context"),
            ]
        )
        result = await VerdictReasoningService(
            FakeVerdictProvider("misleading")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "misleading")

    async def test_contradicted_requires_multiple_groups_and_primary_source(self):
        evidence = report(
            [
                source("one", "group-1", "contradicts", role="primary"),
                source("two", "group-2", "contradicts"),
            ]
        )
        result = await VerdictReasoningService(
            FakeVerdictProvider("contradicted")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "contradicted")
        self.assertEqual(len(result.contradicting_source_ids), 2)

    async def test_unsupported_requires_primary_context_from_multiple_groups(self):
        evidence = report(
            [
                source("one", "group-1", "context", role="primary"),
                source("two", "group-2", "context"),
            ]
        )
        result = await VerdictReasoningService(
            FakeVerdictProvider("unsupported")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "unsupported")

    async def test_outdated_requires_old_support_and_new_contradiction(self):
        evidence = report(
            [
                source("old", "group-1", "supports", role="primary", age_days=900),
                source("new", "group-2", "contradicts", age_days=20),
            ]
        )
        result = await VerdictReasoningService(
            FakeVerdictProvider("outdated")
        ).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "outdated")

    async def test_no_verifiable_passages_means_insufficient_evidence(self):
        item = source("one", "group-1", "supports", role="primary")
        item.evidence_passages = []
        evidence = report([item])
        provider = FakeVerdictProvider("supported")
        result = await VerdictReasoningService(provider).reason(evidence.claim, evidence)

        self.assertEqual(result.verdict, "insufficient_evidence")
        self.assertEqual(provider.calls, 0)

    async def test_reasoner_failure_returns_insufficient_evidence(self):
        class FailingProvider:
            async def reason(self, claim, evidence):
                raise RuntimeError("provider failure")

        evidence = report(
            [
                source("one", "group-1", "supports", role="primary"),
                source("two", "group-2", "supports"),
            ]
        )
        result = await VerdictReasoningService(FailingProvider()).reason(
            evidence.claim, evidence
        )

        self.assertEqual(result.verdict, "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
