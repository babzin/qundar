import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.models.schemas import EvidenceSource
from app.services.llm_client import AnthropicAssessor


class AnthropicAssessorTests(unittest.IsolatedAsyncioTestCase):
    async def test_uses_bounded_timeout_and_retry_settings(self) -> None:
        payload = (
            '{"verdict":"insufficient_evidence","confidence":0.0,'
            '"summary":"The snippets are not sufficient.",'
            '"source_assessments":[],"limitations":["Snippet-only evidence."]}'
        )
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.__aexit__.return_value = False
        mock_client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text=payload)]
        )

        with patch(
            "app.services.llm_client.anthropic.AsyncAnthropic",
            return_value=mock_client,
        ) as client_factory:
            assessor = AnthropicAssessor(
                api_key="test-key",
                model="test-model",
                timeout_seconds=30.0,
                max_retries=1,
            )
            result = await assessor.assess(
                "A sufficiently long example claim.",
                [
                    EvidenceSource(
                        title="Example",
                        url="https://example.com/source",
                        snippet="A short source snippet.",
                    )
                ],
            )

        client_factory.assert_called_once_with(
            api_key="test-key",
            timeout=30.0,
            max_retries=1,
        )
        self.assertEqual(result.verdict, "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
