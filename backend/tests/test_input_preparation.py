import unittest

from app.models.investigation import (
    ClaimExtractionResult,
    ExtractedClaim,
    InvestigationInputRequest,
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


class InputPreparationTests(unittest.IsolatedAsyncioTestCase):
    async def test_auto_detects_search_question(self) -> None:
        service = InputPreparationService()
        result = await service.prepare(
            InvestigationInputRequest(input="When was the first iPhone released?")
        )

        self.assertEqual(result.input_kind, "search")
        self.assertEqual(result.research_question, "When was the first iPhone released?")
        self.assertEqual(result.status, "ready_for_research")

    async def test_auto_detects_url_without_fetching_it(self) -> None:
        service = InputPreparationService()
        result = await service.prepare(
            InvestigationInputRequest(input="https://example.com/article#section")
        )

        self.assertEqual(result.input_kind, "url")
        self.assertEqual(result.normalized_input, "https://example.com/article")
        self.assertEqual(result.status, "awaiting_source_retrieval")
        self.assertIn("has not yet been retrieved", result.limitations[0])

    async def test_accepts_www_link_and_normalises_scheme(self) -> None:
        service = InputPreparationService()
        result = await service.prepare(
            InvestigationInputRequest(input="www.example.com/story")
        )

        self.assertEqual(result.normalized_input, "https://www.example.com/story")

    async def test_rejects_credentials_in_explicit_url(self) -> None:
        with self.assertRaises(ValueError):
            InvestigationInputRequest(
                input="https://user:secret@example.com/article",
                input_type="url",
            )

    async def test_extracts_text_claims_through_provider(self) -> None:
        service = InputPreparationService(claim_extractor=FakeClaimExtractor())
        result = await service.prepare(
            InvestigationInputRequest(
                input="The city opened a new bridge in 2024.",
                input_type="text",
            )
        )

        self.assertEqual(result.input_kind, "text")
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(result.claims[0].checkability, "checkable")

    async def test_rejects_urls_over_2048_characters(self) -> None:
        service = InputPreparationService()
        with self.assertRaises(ValueError):
            await service.prepare(
                InvestigationInputRequest(
                    input="https://example.com/" + ("x" * 2050),
                    input_type="url",
                )
            )

    async def test_auto_detects_malformed_url_as_invalid_input(self) -> None:
        service = InputPreparationService()
        with self.assertRaises(ValueError):
            await service.prepare(
                InvestigationInputRequest(input="https://")
            )

    async def test_normalises_ipv6_host_without_dropping_brackets(self) -> None:
        service = InputPreparationService()
        result = await service.prepare(
            InvestigationInputRequest(
                input="https://[2001:db8::1]:443/resource",
                input_type="url",
            )
        )
        self.assertEqual(result.normalized_input, "https://[2001:db8::1]/resource")

    async def test_search_text_is_bounded(self) -> None:
        service = InputPreparationService(max_search_chars=20)
        with self.assertRaises(ValueError):
            await service.prepare(
                InvestigationInputRequest(
                    input="This is a search query that is too long",
                    input_type="search",
                )
            )


if __name__ == "__main__":
    unittest.main()
