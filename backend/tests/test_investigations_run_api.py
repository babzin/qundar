import unittest

import asyncio

from fastapi.testclient import TestClient

from app.api.v1.investigations import get_investigation_orchestrator
from app.core.security import InMemorySlidingWindowLimiter
from app.main import app
from app.models.reasoning import InvestigationRunReport


class FakeOrchestrator:
    async def run(self, request):
        return InvestigationRunReport(
            input_kind="search",
            submitted_input=request.input,
            status="insufficient_evidence",
            research_question=request.input,
            limitations=["Test response."],
        )


class InvestigationRunApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        app.state.rate_limiter = InMemorySlidingWindowLimiter()
        app.state.investigation_semaphore = asyncio.Semaphore(3)
        app.dependency_overrides[get_investigation_orchestrator] = (
            lambda: FakeOrchestrator()
        )

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_run_endpoint_returns_investigation_report(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/run",
            json={"input": "What happened in the city last year?"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "insufficient_evidence")
        self.assertEqual(response.json()["input_kind"], "search")
        self.assertIn("X-Request-ID", response.headers)
        self.assertEqual(response.headers.get("RateLimit-Limit"), "5")

    def test_run_endpoint_enforces_investigation_rate_limit(self) -> None:
        responses = [
            self.client.post(
                "/api/v1/investigations/run",
                json={"input": "What happened?"},
            )
            for _ in range(6)
        ]

        self.assertTrue(all(item.status_code == 200 for item in responses[:5]))
        self.assertEqual(responses[5].status_code, 429)
        self.assertIn("Retry-After", responses[5].headers)

    def test_request_body_limit_returns_413(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/run",
            json={"input": "x" * 700000},
        )

        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json()["error"]["code"], "request_too_large")

    def test_run_endpoint_rejects_unsupported_url_scheme(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/run",
            json={"input": "file:///etc/passwd", "input_type": "url"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
