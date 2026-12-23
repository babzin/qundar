import unittest

from fastapi.testclient import TestClient

from app.api.v1.verify import get_verification_service
from app.main import app


class ApiErrorResponseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_validation_error_uses_safe_envelope_and_request_id(self) -> None:
        # Override provider setup so this test isolates request validation.
        app.dependency_overrides[get_verification_service] = lambda: object()
        response = self.client.post("/api/v1/verify", json={"claim": "short"})

        self.assertEqual(response.status_code, 422)
        body = response.json()
        self.assertEqual(body["error"]["code"], "invalid_request")
        self.assertEqual(body["error"]["message"], "Request validation failed.")
        self.assertTrue(body["request_id"])
        self.assertEqual(response.headers["x-request-id"], body["request_id"])
        self.assertNotIn("input", str(body["error"]["details"]))

    def test_not_found_uses_error_envelope(self) -> None:
        response = self.client.get("/route-that-does-not-exist")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "http_error")
        self.assertTrue(response.headers.get("x-request-id"))

    def test_security_headers_are_present(self) -> None:
        response = self.client.get("/healthz")

        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["referrer-policy"], "no-referrer")
        self.assertEqual(response.headers["x-frame-options"], "DENY")


if __name__ == "__main__":
    unittest.main()
