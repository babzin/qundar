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


if __name__ == "__main__":
    unittest.main()
