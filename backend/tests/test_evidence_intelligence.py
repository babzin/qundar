import unittest

from app.models.evidence import ModelEvidenceAssessment, EvidencePassage
from app.models.sources import ResearchedSource, SourceRetrievalResult
from app.services.evidence_intelligence import EvidenceIntelligenceService


class FakeAssessor:
    def __init__(self, invalid_quote=False, fail=False):
        self.calls = []
        self.invalid_quote = invalid_quote
        self.fail = fail

    async def assess_source(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("provider unavailable")
        quote = "The report recorded a measurable increase in 2024."
        if self.invalid_quote:
            quote = "This quotation does not exist in the source."
        return ModelEvidenceAssessment(
            stance="supports",
            source_role="primary",
            relevance="high",
            methodology="documented",
            rationale="The source directly reports the stated measurement.",
            evidence_passages=[
                EvidencePassage(
                    quote=quote,
                    explanation="The passage reports the measurement.",
                )
            ],
            limitations=[],
        )


def make_source(url: str, text: str, status="retrieved", method="plain_text"):
    return ResearchedSource(
        search_title="Research report",
        search_url=url,
        search_snippet="Search snippet",
        search_published_date="2024-01-01",
        retrieval=SourceRetrievalResult(
            url=url,
            final_url=url,
            title="Research report",
            publisher="Example publisher",
            published_at="2024-01-01",
            retrieved_at="2026-12-23T00:00:00+00:00",
            retrieval_status=status,
            extraction_method=method if status == "retrieved" else None,
            text=text if status == "retrieved" else "",
            content_sha256=None,
            limitations=[],
        ),
    )


class EvidenceIntelligenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_assesses_source_and_validates_exact_passage(self) -> None:
        text = "The report recorded a measurable increase in 2024."
        assessor = FakeAssessor()
        service = EvidenceIntelligenceService(assessor=assessor)

        report = await service.analyze(
            "The measured value increased in 2024.",
            [make_source("https://example.com/report", text)],
        )

        self.assertEqual(report.sources[0].assessment_status, "assessed")
        self.assertEqual(report.sources[0].stance, "supports")
        self.assertEqual(report.sources[0].evidence_passages[0].quote, text)
        self.assertEqual(report.sources[0].age_days, 1087)
        self.assertEqual(len(assessor.calls), 1)
        self.assertEqual(report.source_independence, "not_established")

    async def test_discards_model_quote_not_found_in_source(self) -> None:
        assessor = FakeAssessor(invalid_quote=True)
        service = EvidenceIntelligenceService(assessor=assessor)

        report = await service.analyze(
            "The measured value increased in 2024.",
            [
                make_source(
                    "https://example.com/report",
                    "The report recorded a measurable increase in 2024.",
                )
            ],
        )

        self.assertEqual(
            report.sources[0].assessment_status,
            "unassessed_no_verifiable_excerpt",
        )
        self.assertIsNone(report.sources[0].stance)
        self.assertEqual(report.sources[0].evidence_passages, [])

    async def test_does_not_assess_inaccessible_sources(self) -> None:
        assessor = FakeAssessor()
        service = EvidenceIntelligenceService(assessor=assessor)

        report = await service.analyze(
            "The measured value increased in 2024.",
            [make_source("https://example.com/private", "", status="inaccessible")],
        )

        self.assertEqual(report.sources[0].assessment_status, "unassessed_inaccessible")
        self.assertEqual(assessor.calls, [])

    async def test_does_not_count_duplicate_content_as_new_assessment(self) -> None:
        text = "The report recorded a measurable increase in 2024."
        assessor = FakeAssessor()
        service = EvidenceIntelligenceService(assessor=assessor)

        report = await service.analyze(
            "The measured value increased in 2024.",
            [
                make_source("https://one.example/report", text),
                make_source("https://two.example/report", text),
            ],
        )

        self.assertEqual(len(assessor.calls), 1)
        self.assertEqual(
            sum(source.assessment_status == "duplicate" for source in report.sources),
            1,
        )
        self.assertEqual(report.distinct_content_groups, 1)

    async def test_provider_failure_is_reported_without_failing_the_whole_report(self) -> None:
        service = EvidenceIntelligenceService(assessor=FakeAssessor(fail=True))

        report = await service.analyze(
            "The measured value increased in 2024.",
            [make_source("https://example.com/report", "A source with retrieved text.")],
        )

        self.assertEqual(report.sources[0].assessment_status, "provider_error")
        self.assertIsNone(report.sources[0].stance)

    async def test_inaccessible_sources_do_not_inflate_distinct_content_groups(self) -> None:
        service = EvidenceIntelligenceService(assessor=FakeAssessor())

        report = await service.analyze(
            "The measured value increased in 2024.",
            [
                make_source("https://example.com/report", "A source with retrieved text."),
                make_source("https://example.com/private", "", status="inaccessible"),
            ],
        )

        self.assertEqual(report.distinct_content_groups, 1)

    async def test_metadata_only_assessment_is_labeled_as_limited(self) -> None:
        assessor = FakeAssessor()
        service = EvidenceIntelligenceService(assessor=assessor)

        report = await service.analyze(
            "The measured value increased in 2024.",
            [
                make_source(
                    "https://social.example/post",
                    "The report recorded a measurable increase in 2024.",
                    method="metadata_only",
                )
            ],
        )

        self.assertTrue(
            any("metadata only" in item for item in report.sources[0].limitations)
        )


if __name__ == "__main__":
    unittest.main()
