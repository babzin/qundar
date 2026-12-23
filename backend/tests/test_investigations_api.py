import unittest

from fastapi.testclient import TestClient

from app.api.v1.investigations import get_input_preparation_service
from app.main import app
from app.models.investigation import (
    ClaimExtractionResult,
    ExtractedClaim,
)
from app.services.input_preparation import InputPreparationService


class FakeClaimExtractor:
    async def extract(self, text: str, max_claims: int = 8) -> ClaimExtractionResult:
        return ClaimExtractionResult(
            claims=[
                ExtractedClaim(
                    text="The city opened a new bridge in 2024.",
                    context="The city opened a new bridge in 2024.",
                    checkability="checkable",
                )
            ],
            limitations=[],
        )


class InvestigationPreparationApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        app.dependency_overrides[get_input_preparation_service] = lambda: (
            InputPreparationService(claim_extractor=FakeClaimExtractor())
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_search_question_is_prepared(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/prepare",
            json={"input": "When was the first iPhone released?"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["input_kind"], "search")
        self.assertEqual(response.json()["research_question"], "When was the first iPhone released?")

    def test_social_media_url_is_accepted_as_unfetched_input(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/prepare",
            json={"input": "https://www.tiktok.com/@public/video/123"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["input_kind"], "url")
        self.assertEqual(response.json()["status"], "awaiting_source_retrieval")

    def test_pasted_text_returns_extracted_claims(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/prepare",
            json={
                "input_type": "text",
                "input": "The city opened a new bridge in 2024.",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["claims"]), 1)
        self.assertEqual(response.json()["claims"][0]["checkability"], "checkable")

    def test_text_extraction_reports_missing_provider(self) -> None:
        app.dependency_overrides[get_input_preparation_service] = lambda: (
            InputPreparationService()
        )
        response = self.client.post(
            "/api/v1/investigations/prepare",
            json={
                "input_type": "text",
                "input": "A sufficiently long paragraph with a factual claim.",
            },
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "http_error")

    def test_rejects_non_http_url_scheme(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/prepare",
            json={"input_type": "url", "input": "file:///etc/passwd"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
