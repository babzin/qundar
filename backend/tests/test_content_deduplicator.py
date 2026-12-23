import unittest

from app.models.sources import ResearchedSource, SourceRetrievalResult
from app.services.content_deduplicator import ContentDeduplicator


def make_source(url: str, text: str, canonical: str | None = None):
    return ResearchedSource(
        search_title="Source",
        search_url=url,
        search_snippet="Snippet",
        retrieval=SourceRetrievalResult(
            url=url,
            final_url=url,
            canonical_url=canonical,
            title="Source",
            publisher="Publisher",
            retrieved_at="2026-12-23T00:00:00+00:00",
            retrieval_status="retrieved",
            extraction_method="plain_text",
            text=text,
            content_sha256=None,
        ),
    )


class ContentDeduplicatorTests(unittest.TestCase):
    def test_same_url_occurrences_receive_distinct_source_ids_and_are_deduplicated(self) -> None:
        text = "The same source was returned twice by the search provider."
        result = ContentDeduplicator().cluster(
            [
                make_source("https://same.example/story", text),
                make_source("https://same.example/story", text),
            ]
        )

        self.assertNotEqual(result.source_ids[0], result.source_ids[1])
        self.assertEqual(len(set(result.content_group_ids.values())), 1)
        self.assertIn(result.source_ids[1], result.duplicate_of)

    def test_groups_exact_duplicate_content(self) -> None:
        text = "This is a sufficiently long article passage about a public policy decision."
        sources = [
            make_source("https://one.example/story", text),
            make_source("https://two.example/story", text),
        ]

        result = ContentDeduplicator().cluster(sources)

        self.assertEqual(len(set(result.content_group_ids.values())), 1)
        self.assertEqual(len(result.relationships), 1)
        self.assertEqual(result.relationships[0].relationship, "exact_duplicate")
        self.assertIn(result.source_ids[1], result.duplicate_of)

    def test_groups_near_duplicate_long_content(self) -> None:
        base = " ".join(
            f"The research report describes a documented public finding number {index}."
            for index in range(100)
        )
        changed = base.replace("documented public finding number 50", "reported public finding number 50")
        result = ContentDeduplicator().cluster(
            [
                make_source("https://one.example/report", base),
                make_source("https://two.example/report", changed),
            ]
        )

        self.assertEqual(len(set(result.content_group_ids.values())), 1)
        self.assertTrue(
            any(item.relationship == "near_duplicate" for item in result.relationships)
        )

    def test_short_similar_text_is_not_near_duplicate(self) -> None:
        result = ContentDeduplicator().cluster(
            [
                make_source("https://one.example/a", "A short report about the local event."),
                make_source("https://two.example/b", "A short report about a local event."),
            ]
        )

        self.assertEqual(len(set(result.content_group_ids.values())), 2)
        self.assertEqual(result.relationships, [])

    def test_same_canonical_url_is_reported_without_claiming_identical_content(self) -> None:
        result = ContentDeduplicator().cluster(
            [
                make_source("https://one.example/a", "First version of the article.", "https://publisher.example/story"),
                make_source("https://two.example/a", "Updated version with different details.", "https://publisher.example/story"),
            ]
        )

        self.assertTrue(
            any(item.relationship == "same_canonical_url" for item in result.relationships)
        )
        self.assertEqual(len(set(result.content_group_ids.values())), 2)


if __name__ == "__main__":
    unittest.main()
