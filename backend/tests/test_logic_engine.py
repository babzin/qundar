import unittest

from app.models.schemas import EvidenceSource, ModelAssessment, SourceAssessment
from app.services.logic_engine import VerificationService


class FakeSearchClient:
    def __init__(self, sources: list[EvidenceSource]) -> None:
        self.sources = sources

    async def search(self, claim: str, limit: int = 5) -> list[EvidenceSource]:
        return self.sources


class FakeAssessor:
    def __init__(self, assessment: ModelAssessment) -> None:
        self.assessment = assessment
        self.called = False

    async def assess(
        self, claim: str, sources: list[EvidenceSource]
    ) -> ModelAssessment:
        self.called = True
        return self.assessment


def source(url: str) -> EvidenceSource:
    return EvidenceSource(
        title="Source",
        url=url,
        snippet="A source snippet.",
    )


class VerificationServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_directional_verdict_requires_two_distinct_hostnames(self) -> None:
        first = source("https://example.com/evidence")
        second = source("https://www.example.com/another-page")
        assessor = FakeAssessor(
            ModelAssessment(
                verdict="supported",
                confidence=0.9,
                summary="The supplied snippets support the claim.",
                source_assessments=[
                    SourceAssessment(
                        source_url=first.url,
                        stance="supports",
                        rationale="The first snippet supports the claim.",
                    ),
                    SourceAssessment(
                        source_url=second.url,
                        stance="supports",
                        rationale="The second snippet supports the claim.",
                    ),
                ],
                limitations=[],
            )
        )
        service = VerificationService(
            search_client=FakeSearchClient([first, second]),
            assessor=assessor,
        )

        result = await service.verify("A sufficiently long example claim.")

        self.assertEqual(result.verdict, "insufficient_evidence")
        self.assertEqual(result.confidence, 0.0)
        self.assertTrue(any("two distinct source hostnames" in item for item in result.limitations))

    async def test_accepts_directional_verdict_from_two_distinct_hostnames(self) -> None:
        first = source("https://publisher-one.example/evidence")
        second = source("https://publisher-two.example/another-page")
        assessor = FakeAssessor(
            ModelAssessment(
                verdict="supported",
                confidence=0.7,
                summary="Both snippets support the claim.",
                source_assessments=[
                    SourceAssessment(
                        source_url=first.url,
                        stance="supports",
                        rationale="The first snippet supports the claim.",
                    ),
                    SourceAssessment(
                        source_url=second.url,
                        stance="supports",
                        rationale="The second snippet supports the claim.",
                    ),
                ],
                limitations=[],
            )
        )
        service = VerificationService(
            search_client=FakeSearchClient([first, second]),
            assessor=assessor,
        )

        result = await service.verify("A sufficiently long example claim.")

        self.assertEqual(result.verdict, "supported")
        self.assertEqual(len(result.evidence), 2)

    async def test_only_attributes_assessment_to_retrieved_urls(self) -> None:
        first = source("https://publisher-one.example/evidence")
        second = source("https://publisher-two.example/evidence")
        assessor = FakeAssessor(
            ModelAssessment(
                verdict="supported",
                confidence=0.7,
                summary="The supplied snippets support the claim.",
                source_assessments=[
                    SourceAssessment(
                        source_url=first.url,
                        stance="supports",
                        rationale="The first snippet supports the claim.",
                    ),
                    SourceAssessment(
                        source_url=second.url,
                        stance="supports",
                        rationale="The second snippet supports the claim.",
                    ),
                    SourceAssessment(
                        source_url="https://unretrieved.example/fake",
                        stance="supports",
                        rationale="This URL was not retrieved.",
                    ),
                ],
                limitations=[],
            )
        )
        service = VerificationService(
            search_client=FakeSearchClient([first, second]),
            assessor=assessor,
        )

        result = await service.verify("A sufficiently long example claim.")

        self.assertEqual(result.verdict, "supported")
        self.assertEqual(len(result.evidence), 2)
        self.assertTrue(all(item.stance == "supports" for item in result.evidence))

    async def test_mixed_verdict_requires_both_evidence_stances(self) -> None:
        first = source("https://publisher-one.example/evidence")
        second = source("https://publisher-two.example/evidence")
        assessor = FakeAssessor(
            ModelAssessment(
                verdict="mixed",
                confidence=0.6,
                summary="The evidence is mixed.",
                source_assessments=[
                    SourceAssessment(
                        source_url=first.url,
                        stance="supports",
                        rationale="This snippet supports the claim.",
                    ),
                    SourceAssessment(
                        source_url=second.url,
                        stance="context",
                        rationale="This snippet provides context only.",
                    ),
                ],
                limitations=[],
            )
        )
        service = VerificationService(
            search_client=FakeSearchClient([first, second]),
            assessor=assessor,
        )

        result = await service.verify("A sufficiently long example claim.")

        self.assertEqual(result.verdict, "insufficient_evidence")
        self.assertTrue(any("both supporting and contradicting" in item for item in result.limitations))

    async def test_no_search_results_produce_insufficient_evidence(self) -> None:
        assessor = FakeAssessor(
            ModelAssessment(
                verdict="supported",
                confidence=1.0,
                summary="This should never be used.",
                source_assessments=[],
                limitations=[],
            )
        )
        service = VerificationService(
            search_client=FakeSearchClient([]),
            assessor=assessor,
        )

        result = await service.verify("A sufficiently long example claim.")

        self.assertEqual(result.verdict, "insufficient_evidence")
        self.assertEqual(result.confidence, 0.0)
        self.assertFalse(assessor.called)


if __name__ == "__main__":
    unittest.main()
