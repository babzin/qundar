import unittest

from fastapi.testclient import TestClient

from app.api.v1.verify import get_verification_service
from app.main import app
from app.models.schemas import EvidenceResult, VerifyResponse


class FakeVerificationService:
    async def verify(self, claim: str) -> VerifyResponse:
        return VerifyResponse(
            claim=claim,
            verdict="insufficient_evidence",
            confidence=0.0,
            summary="The test service has no evidence to assess.",
            evidence=[
                EvidenceResult(
                    title="Example source",
                    url="https://example.com/report",
                    snippet="A short test snippet.",
                    stance=None,
                    rationale=None,
                )
            ],
            limitations=["Test response only."],
        )


class VerificationEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_verification_endpoint_uses_service(self) -> None:
        app.dependency_overrides[get_verification_service] = (
            lambda: FakeVerificationService()
        )

        response = self.client.post(
            "/api/v1/verify",
            json={"claim": "A sufficiently long example claim."},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["verdict"], "insufficient_evidence")
        self.assertEqual(len(response.json()["evidence"]), 1)

    def test_rejects_claim_that_is_too_short(self) -> None:
        app.dependency_overrides[get_verification_service] = (
            lambda: FakeVerificationService()
        )

        response = self.client.post(
            "/api/v1/verify",
            json={"claim": "short"},
        )

        self.assertEqual(response.status_code, 422)

    def test_returns_service_unavailable_without_provider_configuration(self) -> None:
        response = self.client.post(
            "/api/v1/verify",
            json={"claim": "A sufficiently long example claim."},
        )

        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
