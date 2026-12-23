import unittest

from app.services.source_retriever import (
    ArticleHTMLParser,
    SafeSourceRetriever,
    UnsafeDestinationError,
    _public_ip_records,
    normalize_source_url,
)


def addr_info(address: str, family: int = 2):
    return (family, 1, 6, "", (address, 443))


class SourceSafetyTests(unittest.IsolatedAsyncioTestCase):
    def test_rejects_private_loopback_and_link_local_addresses(self) -> None:
        for address in ("127.0.0.1", "10.0.0.4", "169.254.169.254", "::1"):
            with self.subTest(address=address):
                with self.assertRaises(UnsafeDestinationError):
                    _public_ip_records("example.test", 443, [addr_info(address)])

    async def test_public_only_resolver_blocks_local_and_accepts_public_ip(self) -> None:
        from app.services.source_retriever import PublicOnlyResolver

        resolver = PublicOnlyResolver()
        with self.assertRaises(UnsafeDestinationError):
            await resolver.resolve("127.0.0.1", 80)
        records = await resolver.resolve("8.8.8.8", 443)
        self.assertEqual(records[0]["host"], "8.8.8.8")

    def test_accepts_public_dns_address(self) -> None:
        records = _public_ip_records("example.test", 443, [addr_info("8.8.8.8")])
        self.assertEqual(records[0]["host"], "8.8.8.8")

    def test_normalises_url_and_removes_fragment(self) -> None:
        self.assertEqual(
            normalize_source_url("https://Example.com/path?q=1#part"),
            "https://example.com/path?q=1",
        )

    def test_rejects_nonstandard_ports_and_credentials(self) -> None:
        with self.assertRaises(ValueError):
            normalize_source_url("https://example.com:8443/path")
        with self.assertRaises(ValueError):
            normalize_source_url("https://user:pass@example.com/path")

    def test_rejects_whitespace_and_backslash_urls(self) -> None:
        for url in ("https://example.com/a b", "https://example.com" + chr(92) + "private"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    normalize_source_url(url)

    def test_detects_social_platform_hosts(self) -> None:
        from app.services.source_retriever import detect_source_platform

        self.assertEqual(detect_source_platform("https://www.tiktok.com/@user/video/1"), "tiktok")
        self.assertEqual(detect_source_platform("https://x.com/example/status/1"), "x")
        self.assertEqual(detect_source_platform("https://www.youtube.com/watch?v=1"), "youtube")
        self.assertEqual(detect_source_platform("https://example.com/article"), "website")

    def test_rejects_private_ip_url_before_network_access(self) -> None:
        with self.assertRaises(UnsafeDestinationError):
            normalize_source_url("http://127.0.0.1/private")


class ArticleHTMLParserTests(unittest.TestCase):
    def test_extracts_visible_content_and_source_metadata(self) -> None:
        parser = ArticleHTMLParser()
        parser.feed(
            '<html><head><title>Example report</title>'
            '<meta property="og:site_name" content="Example News">'
            '<meta property="article:published_time" content="2026-12-01">'
            '<meta property="og:description" content="A useful description.">'
            '<link rel="canonical" href="https://example.com/canonical">'
            '</head><body><nav>Navigation text</nav>'
            '<article><h1>Headline</h1><p>Evidence in the article.</p>'
            '<script>ignore this injected text</script></article></body></html>'
        )
        parser.close()

        self.assertEqual(parser.title, "Example report")
        self.assertEqual(parser.publisher, "Example News")
        self.assertEqual(parser.metadata["article:published_time"], "2026-12-01")
        self.assertIn("Evidence in the article.", parser.visible_text)
        self.assertNotIn("Navigation text", parser.visible_text)
        self.assertNotIn("injected text", parser.visible_text)
        self.assertEqual(parser.canonical_href, "https://example.com/canonical")


class FakeContent:
    def __init__(self, body: bytes):
        self.body = body

    async def iter_chunked(self, chunk_size: int):
        for offset in range(0, len(self.body), chunk_size):
            yield self.body[offset : offset + chunk_size]


class FakeResponse:
    def __init__(self, status: int, headers: dict, body: bytes = b"", charset="utf-8"):
        self.status = status
        self.headers = headers
        self.content = FakeContent(body)
        self.charset = charset

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def get(self, url, allow_redirects=False):
        self.calls.append(url)
        return self.responses.pop(0)


class FakeSessionFactory:
    def __init__(self, session):
        self.session = session

    def __call__(self, **kwargs):
        return self.session


class SourceRetrieverTests(unittest.IsolatedAsyncioTestCase):
    async def test_retrieves_and_extracts_html(self) -> None:
        body = (
            b'<html><head><title>Example article</title>'
            b'<meta property="og:site_name" content="Example Publisher">'
            b'</head><body><article><p>Evidence from the full article.</p>'
            b'</article></body></html>'
        )
        session = FakeSession(
            [FakeResponse(200, {"Content-Type": "text/html; charset=utf-8"}, body)]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://example.com/article")

        self.assertEqual(result.retrieval_status, "retrieved")
        self.assertEqual(result.title, "Example article")
        self.assertEqual(result.publisher, "Example Publisher")
        self.assertIn("Evidence from the full article.", result.text)
        self.assertEqual(len(result.content_sha256), 64)

    async def test_blocks_redirect_to_private_address(self) -> None:
        session = FakeSession(
            [
                FakeResponse(
                    302,
                    {"Location": "http://127.0.0.1/internal"},
                )
            ]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://example.com/redirect")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.error_code, "unsafe_redirect")
        self.assertEqual(len(session.calls), 1)

    async def test_rejects_oversized_response(self) -> None:
        session = FakeSession(
            [
                FakeResponse(
                    200,
                    {"Content-Type": "text/plain"},
                    b"x" * 1200,
                )
            ]
        )
        retriever = SafeSourceRetriever(
            max_bytes=1024,
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://example.com/large")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.error_code, "content_too_large")

    async def test_follows_safe_redirect_and_records_final_url(self) -> None:
        body = b"<html><head><title>Redirected page</title></head><body><p>Final article content.</p></body></html>"
        session = FakeSession(
            [
                FakeResponse(302, {"Location": "/final"}),
                FakeResponse(200, {"Content-Type": "text/html"}, body),
            ]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://example.com/start")

        self.assertEqual(result.retrieval_status, "retrieved")
        self.assertEqual(result.final_url, "https://example.com/final")
        self.assertEqual(len(session.calls), 2)

    async def test_uses_metadata_only_when_page_body_is_not_exposed(self) -> None:
        body = (
            b'<html><head><title>Social post</title>'
            b'<meta property="og:description" content="The post description.">'
            b'</head><body><script>dynamic content</script></body></html>'
        )
        session = FakeSession(
            [FakeResponse(200, {"Content-Type": "text/html"}, body)]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://www.tiktok.com/@user/video/1")

        self.assertEqual(result.retrieval_status, "retrieved")
        self.assertEqual(result.platform, "tiktok")
        self.assertEqual(result.extraction_method, "metadata_only")
        self.assertEqual(result.text, "The post description.")
        self.assertTrue(any("Only page metadata" in item for item in result.limitations))

    async def test_reports_unsupported_content_type(self) -> None:
        session = FakeSession(
            [FakeResponse(200, {"Content-Type": "application/pdf"}, b"%PDF")]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://example.com/report.pdf")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.error_code, "unsupported_content_type")

    async def test_respects_robots_disallow_rules(self) -> None:
        robots = b"User-agent: *\nDisallow: /private\n"
        session = FakeSession(
            [FakeResponse(200, {"Content-Type": "text/plain"}, robots)]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=True,
        )

        result = await retriever.fetch("https://example.com/private/article")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.error_code, "robots_disallowed")
        self.assertEqual(len(session.calls), 1)

    async def test_allows_fetch_when_robots_file_is_missing(self) -> None:
        session = FakeSession(
            [
                FakeResponse(404, {}),
                FakeResponse(200, {"Content-Type": "text/plain"}, b"Article body."),
            ]
        )
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=True,
        )

        result = await retriever.fetch("https://example.com/article")

        self.assertEqual(result.retrieval_status, "retrieved")
        self.assertEqual(len(session.calls), 2)

    async def test_fails_closed_when_robots_policy_is_inaccessible(self) -> None:
        session = FakeSession([FakeResponse(403, {})])
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=True,
        )

        result = await retriever.fetch("https://example.com/article")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.error_code, "robots_unavailable")
        self.assertEqual(len(session.calls), 1)

    async def test_reports_access_restricted_without_bypassing(self) -> None:
        session = FakeSession([FakeResponse(403, {})])
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://example.com/private")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.error_code, "access_restricted")

    async def test_inaccessible_social_source_is_labelled(self) -> None:
        session = FakeSession([FakeResponse(403, {})])
        retriever = SafeSourceRetriever(
            session_factory=FakeSessionFactory(session),
            connector_factory=lambda **kwargs: None,
            respect_robots=False,
        )

        result = await retriever.fetch("https://www.instagram.com/p/example")

        self.assertEqual(result.retrieval_status, "inaccessible")
        self.assertEqual(result.platform, "instagram")


if __name__ == "__main__":
    unittest.main()
