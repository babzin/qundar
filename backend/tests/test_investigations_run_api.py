import unittest

from fastapi.testclient import TestClient

from app.api.v1.investigations import get_investigation_orchestrator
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

    def test_run_endpoint_rejects_unsupported_url_scheme(self) -> None:
        response = self.client.post(
            "/api/v1/investigations/run",
            json={"input": "file:///etc/passwd", "input_type": "url"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
