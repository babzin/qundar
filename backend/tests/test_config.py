import unittest

from pydantic import ValidationError

from app.core.config import Settings


class SettingsTests(unittest.TestCase):
    def test_parses_explicit_http_origins(self) -> None:
        settings = Settings(
            cors_origins="http://localhost:3000, https://qundar.example/"
        )

        self.assertEqual(
            settings.allowed_origins,
            ["http://localhost:3000", "https://qundar.example"],
        )

    def test_rejects_cors_entries_with_paths(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(cors_origins="https://qundar.example/untrusted-path")

    def test_rejects_wildcard_cors_origin(self) -> None:
        for origin in ("*", "https://*", "https://*.qundar.example"):
            with self.subTest(origin=origin):
                with self.assertRaises(ValidationError):
                    Settings(cors_origins=origin)

    def test_rejects_invalid_ports(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(cors_origins="https://qundar.example:99999")

    def test_rejects_malformed_ipv6_origins(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(cors_origins="https://[invalid")

    def test_accepts_bounded_resource_defaults(self) -> None:
        settings = Settings()
        self.assertEqual(settings.max_input_chars, 20000)
        self.assertEqual(settings.max_sources_per_claim, 5)
        self.assertEqual(settings.max_claims_per_investigation, 3)
        self.assertEqual(settings.max_total_sources_per_investigation, 15)
        self.assertEqual(settings.max_request_body_bytes, 600000)
        self.assertEqual(settings.rate_limit_requests_per_minute, 10)
        self.assertEqual(settings.rate_limit_investigations_per_minute, 5)
        self.assertEqual(settings.max_redirects, 3)

    def test_rejects_unbounded_resource_configuration(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(max_sources_per_claim=1000)
        with self.assertRaises(ValidationError):
            Settings(max_total_sources_per_investigation=1000)
        with self.assertRaises(ValidationError):
            Settings(max_claims_per_investigation=1000)
        with self.assertRaises(ValidationError):
            Settings(max_request_body_bytes=100_000_000)
        with self.assertRaises(ValidationError):
            Settings(rate_limit_investigations_per_minute=1000)
        with self.assertRaises(ValidationError):
            Settings(max_source_bytes=100_000_000)
        with self.assertRaises(ValidationError):
            Settings(max_concurrent_investigations=0)


if __name__ == "__main__":
    unittest.main()
