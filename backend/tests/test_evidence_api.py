import unittest

from fastapi.testclient import TestClient

from app.api.v1.evidence import get_evidence_intelligence_service
from app.main import app
from app.models.evidence import EvidenceIntelligenceReport


class FakeEvidenceService:
    async def analyze(self, claim: str, sources):
        return EvidenceIntelligenceReport(
            claim=claim,
            sources=[],
            relationships=[],
            distinct_content_groups=0,
            limitations=["No sources were included in this test response."],
        )


class EvidenceApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        app.dependency_overrides[get_evidence_intelligence_service] = (
            lambda: FakeEvidenceService()
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_analyze_endpoint_returns_evidence_contract(self) -> None:
        response = self.client.post(
            "/api/v1/evidence/analyze",
            json={
                "claim": "A sufficiently clear factual claim.",
                "sources": [
                    {
                        "search_title": "Example source",
                        "search_url": "https://example.com/report",
                        "search_snippet": "Search snippet",
                        "retrieval": {
                            "url": "https://example.com/report",
                            "final_url": "https://example.com/report",
                            "title": "Example source",
                            "publisher": "Example publisher",
                            "retrieved_at": "2026-12-23T00:00:00+00:00",
                            "retrieval_status": "retrieved",
                            "extraction_method": "plain_text",
                            "text": "The source reports a relevant factual result.",
                            "content_sha256": "c" * 64,
                        },
                    }
                ],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["claim"], "A sufficiently clear factual claim.")
        self.assertEqual(response.json()["source_independence"], "not_established")

    def test_rejects_excessive_source_text(self) -> None:
        response = self.client.post(
            "/api/v1/evidence/analyze",
            json={
                "claim": "A sufficiently clear factual claim.",
                "sources": [
                    {
                        "search_title": "Example source",
                        "search_url": "https://example.com/report",
                        "retrieval": {
                            "url": "https://example.com/report",
                            "retrieved_at": "2026-12-23T00:00:00+00:00",
                            "retrieval_status": "retrieved",
                            "text": "x" * 100001,
                        },
                    }
                ],
            },
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
