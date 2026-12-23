import unittest

from app.models.evidence import EvidenceIntelligenceReport
from app.models.investigation import (
    ExtractedClaim,
    InvestigationInputRequest,
    PreparedInvestigation,
    ClaimExtractionResult,
)
from app.models.reasoning import (
    ClaimVerdictResult,
    QuestionAnswerResult,
)
from app.models.sources import (
    ResearchSearchResponse,
    ResearchedSource,
    SourceRetrievalResult,
)
from app.services.investigation_orchestrator import InvestigationOrchestrator


CLAIM = "The city opened a new bridge in 2024."


def make_retrieved(url="https://example.com/article", text="The city opened a new bridge in 2024."):
    return SourceRetrievalResult(
        url=url,
        final_url=url,
        title="Example article",
        publisher="Example publisher",
        retrieved_at="2026-12-23T00:00:00+00:00",
        retrieval_status="retrieved",
        extraction_method="html_text",
        text=text,
        content_sha256="d" * 64,
    )


def empty_evidence(claim):
    return EvidenceIntelligenceReport(
        claim=claim,
        sources=[],
        relationships=[],
        distinct_content_groups=0,
        limitations=[],
    )


class FakePreparer:
    def __init__(self, prepared):
        self.prepared = prepared

    async def prepare(self, request):
        return self.prepared


class FakeClaimExtractor:
    def __init__(self, claims):
        self.claims = claims
        self.calls = []

    async def extract(self, text, max_claims=8):
        self.calls.append(text)
        return ClaimExtractionResult(claims=self.claims[:max_claims])


class FakeRetriever:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def fetch(self, url):
        self.calls.append(url)
        return self.result


class FakeResearch:
    def __init__(self, sources):
        self.sources = sources
        self.calls = []

    async def search_and_retrieve(self, query, limit=5):
        self.calls.append((query, limit))
        return ResearchSearchResponse(
            query=query,
            sources=self.sources[:limit],
            limitations=[],
        )


class FakeEvidence:
    def __init__(self):
        self.calls = []

    async def analyze(self, claim, sources):
        self.calls.append((claim, len(sources)))
        return empty_evidence(claim)


class FakeVerdicts:
    def __init__(self):
        self.calls = []

    async def reason(self, claim, evidence):
        self.calls.append(claim)
        verdict = "supported" if evidence.sources else "insufficient_evidence"
        return ClaimVerdictResult(
            claim=claim,
            verdict=verdict,
            summary="Test result.",
            explanation="Test explanation.",
            limitations=evidence.limitations,
            evidence=evidence,
        )


class FakeQuestionAnswers:
    async def answer(self, question, evidence):
        return QuestionAnswerResult(
            status="answered" if evidence.sources else "insufficient_evidence",
            answer="A short answer." if evidence.sources else "Insufficient evidence.",
            source_ids=[],
            limitations=[],
        )


def make_research_source(index=0):
    url = f"https://source{index}.example/report"
    return ResearchedSource(
        search_title=f"Source {index}",
        search_url=url,
        search_snippet="Search snippet",
        retrieval=make_retrieved(url, "Retrieved source content."),
    )


def make_orchestrator(prepared, sources=None, retrieved=None, claims=None, max_total=15):
    extractor = FakeClaimExtractor(
        claims or [ExtractedClaim(text=CLAIM, checkability="checkable")]
    )
    retriever = FakeRetriever(retrieved or make_retrieved())
    research = FakeResearch(sources or [make_research_source(0)])
    evidence = FakeEvidence()
    verdicts = FakeVerdicts()
    orchestrator = InvestigationOrchestrator(
        input_preparer=FakePreparer(prepared),
        claim_extractor=extractor,
        source_retriever=retriever,
        research_service=research,
        evidence_service=evidence,
        verdict_service=verdicts,
        question_answer_service=FakeQuestionAnswers(),
        max_claims=3,
        max_sources_per_claim=5,
        max_total_sources=max_total,
    )
    return orchestrator, extractor, retriever, research, evidence, verdicts


class InvestigationOrchestratorTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_question_uses_question_answer_flow(self):
        prepared = PreparedInvestigation(
            input_kind="search",
            submitted_input="What happened in 2024?",
            normalized_input="What happened in 2024?",
            research_question="What happened in 2024?",
            status="ready_for_research",
        )
        orchestrator, _, _, research, evidence, _ = make_orchestrator(prepared)

        result = await orchestrator.run(
            InvestigationInputRequest(input="What happened in 2024?")
        )

        self.assertEqual(result.status, "completed")
        self.assertEqual(result.answer.status, "answered")
        self.assertEqual(len(research.calls), 1)
        self.assertEqual(len(evidence.calls), 1)

    async def test_url_input_retrieves_then_extracts_claims(self):
        prepared = PreparedInvestigation(
            input_kind="url",
            submitted_input="https://example.com/article",
            normalized_input="https://example.com/article",
            status="awaiting_source_retrieval",
        )
        orchestrator, extractor, retriever, research, _, verdicts = make_orchestrator(
            prepared
        )

        result = await orchestrator.run(
            InvestigationInputRequest(
                input="https://example.com/article",
                input_type="url",
            )
        )

        self.assertEqual(result.input_kind, "url")
        self.assertEqual(result.submitted_source.retrieval_status, "retrieved")
        self.assertEqual(len(extractor.calls), 1)
        self.assertEqual(len(retriever.calls), 1)
        self.assertEqual(len(research.calls), 1)
        self.assertEqual(len(verdicts.calls), 1)

    async def test_inaccessible_submitted_url_stops_before_claim_research(self):
        prepared = PreparedInvestigation(
            input_kind="url",
            submitted_input="https://example.com/private",
            normalized_input="https://example.com/private",
            status="awaiting_source_retrieval",
        )
        inaccessible = SourceRetrievalResult(
            url="https://example.com/private",
            retrieved_at="2026-12-23T00:00:00+00:00",
            retrieval_status="inaccessible",
            error_code="access_restricted",
            limitations=["Access is restricted."],
        )
        orchestrator, extractor, _, research, _, _ = make_orchestrator(
            prepared, retrieved=inaccessible
        )

        result = await orchestrator.run(
            InvestigationInputRequest(
                input="https://example.com/private",
                input_type="url",
            )
        )

        self.assertEqual(result.status, "insufficient_evidence")
        self.assertEqual(len(extractor.calls), 0)
        self.assertEqual(research.calls, [])

    async def test_pasted_text_claims_are_verified(self):
        prepared = PreparedInvestigation(
            input_kind="text",
            submitted_input="The city opened a new bridge in 2024.",
            normalized_input="The city opened a new bridge in 2024.",
            claims=[ExtractedClaim(text=CLAIM, checkability="checkable")],
            status="ready_for_research",
        )
        orchestrator, _, _, research, _, _ = make_orchestrator(prepared)

        result = await orchestrator.run(
            InvestigationInputRequest(
                input="The city opened a new bridge in 2024.",
                input_type="text",
            )
        )

        self.assertEqual(len(result.claim_results), 1)
        self.assertEqual(len(research.calls), 1)

    async def test_source_budget_is_enforced_across_multiple_claims(self):
        prepared = PreparedInvestigation(
            input_kind="text",
            submitted_input="Several factual statements.",
            normalized_input="Several factual statements.",
            claims=[
                ExtractedClaim(text=CLAIM, checkability="checkable"),
                ExtractedClaim(
                    text="The new railway line began service in 2025.",
                    checkability="checkable",
                ),
            ],
            status="ready_for_research",
        )
        orchestrator, _, _, research, _, verdicts = make_orchestrator(
            prepared,
            sources=[make_research_source(0)],
            max_total=1,
        )

        result = await orchestrator.run(
            InvestigationInputRequest(
                input="Several factual statements.",
                input_type="text",
            )
        )

        self.assertEqual(len(result.claim_results), 2)
        self.assertEqual(len(research.calls), 1)
        self.assertEqual(result.claim_results[1].verdict, "insufficient_evidence")
        self.assertEqual(len(verdicts.calls), 2)

    async def test_non_checkable_statement_is_not_sent_to_search(self):
        prepared = PreparedInvestigation(
            input_kind="text",
            submitted_input="This is the best city in the world.",
            normalized_input="This is the best city in the world.",
            claims=[
                ExtractedClaim(
                    text="This is the best city in the world.",
                    checkability="not_checkable",
                )
            ],
            status="ready_for_research",
        )
        orchestrator, _, _, research, _, _ = make_orchestrator(prepared)

        result = await orchestrator.run(
            InvestigationInputRequest(
                input="This is the best city in the world.",
                input_type="text",
            )
        )

        self.assertEqual(result.claim_results[0].verdict, "insufficient_evidence")
        self.assertEqual(research.calls, [])


if __name__ == "__main__":
    unittest.main()
