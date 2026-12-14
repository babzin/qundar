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


class VerificationServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_attributes_assessment_to_retrieved_urls(self) -> None:
        source = EvidenceSource(
            title="Known source",
            url="https://example.com/evidence",
            snippet="A source snippet.",
        )
        assessor = FakeAssessor(
            ModelAssessment(
                verdict="supported",
                confidence=0.7,
                summary="The supplied snippet supports the claim.",
                source_assessments=[
                    SourceAssessment(
                        source_url=source.url,
                        stance="supports",
                        rationale="The snippet directly supports the claim.",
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
            search_client=FakeSearchClient([source]),
            assessor=assessor,
        )

        result = await service.verify("A sufficiently long example claim.")

        self.assertEqual(result.verdict, "supported")
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.evidence[0].stance, "supports")
        self.assertEqual(
            result.evidence[0].rationale,
            "The snippet directly supports the claim.",
        )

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
