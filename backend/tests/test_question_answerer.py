import unittest

from app.models.evidence import (
    EvidenceIntelligenceReport,
    EvidencePassage,
    EvidenceSourceResult,
)
from app.models.reasoning import QuestionAnswerAssessment
from app.services.question_answerer import QuestionAnswerService


def evidence(stances=("supports",)):
    sources = []
    for index, stance in enumerate(stances):
        sources.append(
            EvidenceSourceResult(
                source_id=f"source-{index}",
                url=f"https://source-{index}.example/report",
                title=f"Source {index}",
                platform="website",
                retrieval_status="retrieved",
                content_group_id=f"group-{index}",
                assessment_status="assessed",
                stance=stance,
                source_role="secondary",
                relevance="high",
                methodology="documented",
                rationale="Relevant source.",
                evidence_passages=[
                    EvidencePassage(
                        quote="The source records a relevant factual finding.",
                        explanation="This is relevant to the question.",
                    )
                ],
            )
        )
    return EvidenceIntelligenceReport(
        claim="What does the evidence establish?",
        sources=sources,
        relationships=[],
        distinct_content_groups=len(sources),
        limitations=[],
    )


class FakeQuestionProvider:
    def __init__(self, source_ids):
        self.source_ids = source_ids
        self.calls = 0

    async def answer(self, question, evidence_report):
        self.calls += 1
        return QuestionAnswerAssessment(
            answer="The available evidence supports this concise answer.",
            source_ids=self.source_ids,
            limitations=[],
        )


class QuestionAnswerServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_answer_with_validated_source_ids(self):
        report = evidence()
        service = QuestionAnswerService(FakeQuestionProvider(["source-0"]))

        result = await service.answer("What happened?", report)

        self.assertEqual(result.status, "answered")
        self.assertEqual(result.source_ids, ["source-0"])

    async def test_discards_unknown_source_ids(self):
        report = evidence()
        service = QuestionAnswerService(
            FakeQuestionProvider(["not-in-report"])
        )

        result = await service.answer("What happened?", report)

        self.assertEqual(result.status, "insufficient_evidence")
        self.assertEqual(result.source_ids, [])

    async def test_does_not_cite_unrelated_sources(self):
        report = evidence(("unrelated",))
        provider = FakeQuestionProvider(["source-0"])
        result = await QuestionAnswerService(provider).answer("What happened?", report)

        self.assertEqual(result.status, "insufficient_evidence")
        self.assertEqual(provider.calls, 0)

    async def test_provider_failure_is_reported_as_insufficient(self):
        class FailingProvider:
            async def answer(self, question, evidence_report):
                raise RuntimeError("provider failure")

        result = await QuestionAnswerService(FailingProvider()).answer(
            "What happened?", evidence()
        )

        self.assertEqual(result.status, "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
