import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.models.investigation import ClaimExtractionResult
from app.services.claim_extractor import AnthropicClaimExtractor


class AnthropicClaimExtractorTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_returns_verbatim_non_duplicate_claims(self) -> None:
        payload = (
            '{"claims":['
            '{"text":"The city opened a new bridge in 2024.",'
            '"context":"The city opened a new bridge in 2024.",'
            '"checkability":"checkable"},'
            '{"text":"The city opened a new bridge in 2024.",'
            '"context":"The city opened a new bridge in 2024.",'
            '"checkability":"checkable"},'
            '{"text":"A fabricated claim that is not in the text.",'
            '"context":"","checkability":"checkable"}'
            '],"limitations":[]}'
        )
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.__aexit__.return_value = False
        mock_client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text=payload)]
        )

        with patch(
            "app.services.claim_extractor.anthropic.AsyncAnthropic",
            return_value=mock_client,
        ):
            extractor = AnthropicClaimExtractor("test-key", "test-model")
            result = await extractor.extract(
                "The city opened a new bridge in 2024.",
                max_claims=5,
            )

        self.assertIsInstance(result, ClaimExtractionResult)
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(result.claims[0].text, "The city opened a new bridge in 2024.")
        self.assertTrue(any("omitted" in item for item in result.limitations))

    async def test_limits_number_of_extracted_claims(self) -> None:
        claims = [
            {
                "text": f"The verified event number {number} happened in 2024.",
                "context": "",
                "checkability": "checkable",
            }
            for number in range(1, 4)
        ]
        import json

        source_text = " ".join(item["text"] for item in claims)
        payload = json.dumps({"claims": claims, "limitations": []})
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.__aexit__.return_value = False
        mock_client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text=payload)]
        )

        with patch(
            "app.services.claim_extractor.anthropic.AsyncAnthropic",
            return_value=mock_client,
        ):
            extractor = AnthropicClaimExtractor("test-key", "test-model")
            result = await extractor.extract(source_text, max_claims=2)

        self.assertEqual(len(result.claims), 2)
        self.assertTrue(any("limited to the first 2" in item for item in result.limitations))


if __name__ == "__main__":
    unittest.main()
