import asyncio
import hashlib
import ipaddress
import re
import socket
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlsplit, urlunsplit

import aiohttp
from aiohttp.abc import AbstractResolver

from app.models.investigation import validate_http_url
from app.models.sources import SourceRetrievalResult


def detect_source_platform(url: str) -> str:
    try:
        hostname = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return "website"
    if hostname == "x.com" or hostname.endswith(".x.com") or hostname == "twitter.com" or hostname.endswith(".twitter.com"):
        return "x"
    if hostname == "facebook.com" or hostname.endswith(".facebook.com") or hostname == "fb.watch":
        return "facebook"
    if hostname == "instagram.com" or hostname.endswith(".instagram.com"):
        return "instagram"
    if hostname == "tiktok.com" or hostname.endswith(".tiktok.com"):
        return "tiktok"
    if hostname == "youtube.com" or hostname.endswith(".youtube.com") or hostname == "youtu.be":
        return "youtube"
    return "website"


class UnsafeDestinationError(OSError):
    """Raised when a URL resolves to a non-public network destination."""


class PayloadTooLargeError(Exception):
    """Raised when a source response exceeds the configured byte limit."""


class ArticleHTMLParser(HTMLParser):
    SKIP_TAGS = {
        "script", "style", "noscript", "svg", "nav", "header", "footer",
        "aside", "form", "button", "iframe", "template",
    }
    BLOCK_TAGS = {
        "p", "div", "article", "main", "section", "h1", "h2", "h3",
        "h4", "li", "blockquote", "br", "tr",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.metadata: dict[str, str] = {}
        self.canonical_href: str | None = None
        self.time_value: str | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        attributes = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()

        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
            return

        if tag == "title":
            self.in_title = True
        if tag in self.BLOCK_TAGS and self.skip_depth == 0:
            self.text_parts.append(" ")

        if tag == "meta":
            key = (
                attributes.get("property")
                or attributes.get("name")
                or attributes.get("itemprop")
            ).lower()
            value = attributes.get("content", "").strip()
            if key and value:
                self.metadata[key] = value[:2000]

        if tag == "link" and "canonical" in attributes.get("rel", "").lower():
            self.canonical_href = attributes.get("href") or None

        if tag == "time" and attributes.get("datetime"):
            self.time_value = attributes["datetime"][:100]

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1
            return
        if tag == "title":
            self.in_title = False
        if tag in self.BLOCK_TAGS and self.skip_depth == 0:
            self.text_parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        cleaned = data.strip()
        if not cleaned:
            return
        if self.in_title:
            self.title_parts.append(cleaned)
        else:
            self.text_parts.append(cleaned)

    @property
    def title(self) -> str | None:
        return " ".join(self.title_parts).strip() or (
            self.metadata.get("og:title")
            or self.metadata.get("twitter:title")
        )

    @property
    def visible_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.text_parts)).strip()

    @property
    def description(self) -> str | None:
        return (
            self.metadata.get("og:description")
            or self.metadata.get("description")
            or self.metadata.get("twitter:description")
        )

    @property
    def publisher(self) -> str | None:
        return self.metadata.get("og:site_name")


def _public_ip_records(host: str, port: int, infos) -> list[dict]:
    records = []
    seen = set()
    for family, socktype, proto, _canonname, sockaddr in infos:
        address = ipaddress.ip_address(sockaddr[0])
        if not address.is_global:
            raise UnsafeDestinationError("A non-public network address was returned.")
        key = (str(address), family)
        if key in seen:
            continue
        seen.add(key)
        records.append(
            {
                "hostname": host,
                "host": str(address),
                "port": port,
                "family": family,
                "proto": proto or socktype,
                "flags": socket.AI_NUMERICHOST,
            }
        )
    if not records:
        raise OSError("The hostname did not resolve to a usable address.")
    return records


class PublicOnlyResolver(AbstractResolver):
    """Resolve DNS once and give aiohttp only validated public IP addresses."""

    async def resolve(
        self, host: str, port: int = 0, family: int = socket.AF_INET
    ) -> list[dict]:
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            loop = asyncio.get_running_loop()
            infos = await loop.getaddrinfo(
                host,
                port,
                family=family,
                type=socket.SOCK_STREAM,
            )
        else:
            if not address.is_global:
                raise UnsafeDestinationError("A non-public IP address was requested.")
            resolved_family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
            infos = [
                (
                    resolved_family,
                    socket.SOCK_STREAM,
                    socket.IPPROTO_TCP,
                    "",
                    (str(address), port),
                )
            ]
        return _public_ip_records(host, port, infos)

    async def close(self) -> None:
        return None


def normalize_source_url(value: str) -> str:
    candidate = validate_http_url(value)
    parsed = urlsplit(candidate)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("The URL does not contain a hostname.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise UnsafeDestinationError("The URL targets a non-public IP address.")

    port = parsed.port
    expected_port = 443 if scheme == "https" else 80
    if port not in (None, expected_port):
        raise ValueError("Only standard HTTP and HTTPS ports are allowed.")
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = host
    path = parsed.path or "/"
    return urlunsplit((scheme, netloc, path, parsed.query, ""))


class SafeSourceRetriever:
    ALLOWED_CONTENT_TYPES = {
        "text/html",
        "application/xhtml+xml",
        "text/plain",
    }
    REDIRECT_STATUSES = {301, 302, 303, 307, 308}
    USER_AGENT = "QundarResearch"

    def __init__(
        self,
        max_bytes: int = 1_000_000,
        max_redirects: int = 3,
        timeout_seconds: float = 15.0,
        session_factory=None,
        connector_factory=None,
        resolver_factory=PublicOnlyResolver,
        respect_robots: bool = True,
    ) -> None:
        self.max_bytes = min(max(max_bytes, 1024), 5_000_000)
        self.max_redirects = min(max(max_redirects, 0), 5)
        self.timeout_seconds = min(max(timeout_seconds, 1.0), 60.0)
        self.session_factory = session_factory or aiohttp.ClientSession
        self.connector_factory = connector_factory or aiohttp.TCPConnector
        self.resolver_factory = resolver_factory
        self.respect_robots = respect_robots
        self._robots_cache: dict[str, RobotFileParser | bool | None] = {}

    @staticmethod
    def _inaccessible(
        url: str,
        error_code: str,
        limitation: str,
        final_url: str | None = None,
        http_status: int | None = None,
        content_type: str | None = None,
    ) -> SourceRetrievalResult:
        return SourceRetrievalResult(
            url=url,
            final_url=final_url,
            platform=detect_source_platform(final_url or url),
            content_type=content_type,
            http_status=http_status,
            retrieved_at=datetime.now(timezone.utc).isoformat(),
            retrieval_status="inaccessible",
            error_code=error_code,
            limitations=[limitation],
        )

    async def _read_limited(self, response, max_bytes: int | None = None) -> bytes:
        byte_limit = self.max_bytes if max_bytes is None else min(max_bytes, self.max_bytes)
        declared_length = response.headers.get("Content-Length")
        if declared_length:
            try:
                if int(declared_length) > byte_limit:
                    raise PayloadTooLargeError
            except ValueError:
                pass

        chunks = []
        total = 0
        async for chunk in response.content.iter_chunked(65536):
            total += len(chunk)
            if total > byte_limit:
                raise PayloadTooLargeError
            chunks.append(chunk)
        return b"".join(chunks)

    async def _robots_error(self, session, target_url: str) -> str | None:
        parsed = urlsplit(target_url)
        origin = urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))
        if origin in self._robots_cache:
            policy = self._robots_cache[origin]
            if policy is False:
                return "robots_unavailable"
            if policy is None:
                return None
            return None if policy.can_fetch(self.USER_AGENT, target_url) else "robots_disallowed"

        robots_url = origin + "/robots.txt"
        current_robots_url = robots_url
        try:
            for redirect_count in range(self.max_redirects + 1):
                async with session.get(current_robots_url, allow_redirects=False) as response:
                    if response.status in self.REDIRECT_STATUSES:
                        location = response.headers.get("Location")
                        if not location or redirect_count >= self.max_redirects:
                            self._robots_cache[origin] = False
                            return "robots_unavailable"
                        try:
                            current_robots_url = normalize_source_url(
                                urljoin(current_robots_url, location)
                            )
                        except (ValueError, UnsafeDestinationError):
                            self._robots_cache[origin] = False
                            return "robots_unavailable"
                        continue

                    if response.status in {404, 410, 204, 205}:
                        self._robots_cache[origin] = None
                        return None
                    if response.status in {401, 403, 407, 429} or response.status >= 500:
                        self._robots_cache[origin] = False
                        return "robots_unavailable"
                    if response.status < 200 or response.status >= 300:
                        self._robots_cache[origin] = False
                        return "robots_unavailable"

                    content_type = (
                        response.headers.get("Content-Type", "")
                        .split(";", 1)[0]
                        .strip()
                        .lower()
                    )
                    if content_type != "text/plain":
                        self._robots_cache[origin] = False
                        return "robots_unavailable"
                    body = await self._read_limited(
                        response, max_bytes=min(self.max_bytes, 262144)
                    )
                    parser = RobotFileParser(current_robots_url)
                    parser.parse(self._decode(body, getattr(response, "charset", None)).splitlines())
                    self._robots_cache[origin] = parser
                    return None if parser.can_fetch(self.USER_AGENT, target_url) else "robots_disallowed"
        except (PayloadTooLargeError, aiohttp.ClientError, asyncio.TimeoutError, OSError):
            self._robots_cache[origin] = False
            return "robots_unavailable"

        self._robots_cache[origin] = False
        return "robots_unavailable"

    @staticmethod
    def _decode(body: bytes, charset: str | None) -> str:
        if charset:
            try:
                return body.decode(charset, errors="replace")
            except LookupError:
                pass
        return body.decode("utf-8", errors="replace")

    def _parse_document(
        self,
        url: str,
        final_url: str,
        content_type: str,
        status: int,
        body: bytes,
        charset: str | None,
    ) -> SourceRetrievalResult:
        decoded = self._decode(body, charset)
        limitations = []
        hostname = urlsplit(final_url).hostname or "Unknown publisher"

        if content_type == "text/plain":
            text = re.sub(r"\s+", " ", decoded).strip()
            title = hostname
            publisher = hostname
            published_at = None
            canonical_url = None
            extraction_method = "plain_text"
        else:
            parser = ArticleHTMLParser()
            parser.feed(decoded)
            parser.close()
            visible_text = parser.visible_text
            description = parser.description or ""
            if visible_text:
                text = visible_text
                extraction_method = "html_text"
            elif description:
                text = description
                extraction_method = "metadata_only"
                limitations.append(
                    "Only page metadata was accessible; the full article or post body was not extracted."
                )
            else:
                return self._inaccessible(
                    url,
                    "no_extractable_text",
                    "The page loaded, but no readable article or post text could be extracted.",
                    final_url=final_url,
                    http_status=status,
                    content_type=content_type,
                )

            title = parser.title or hostname
            publisher = parser.publisher or hostname
            published_at = (
                parser.metadata.get("article:published_time")
                or parser.metadata.get("datepublished")
                or parser.time_value
            )
            canonical_url = None
            if parser.canonical_href:
                try:
                    canonical_url = normalize_source_url(
                        urljoin(final_url, parser.canonical_href)
                    )
                except (ValueError, UnsafeDestinationError):
                    canonical_url = None

        if not text:
            return self._inaccessible(
                url,
                "no_extractable_text",
                "No readable text was found in the retrieved source.",
                final_url=final_url,
                http_status=status,
                content_type=content_type,
            )

        full_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if len(text) > 100000:
            text = text[:100000]
            limitations.append(
                "Extracted text was truncated to the 100000-character report limit."
            )

        return SourceRetrievalResult(
            url=url,
            final_url=final_url,
            platform=detect_source_platform(final_url),
            canonical_url=canonical_url,
            title=title[:500],
            publisher=publisher[:200],
            published_at=published_at,
            content_type=content_type,
            http_status=status,
            retrieved_at=datetime.now(timezone.utc).isoformat(),
            retrieval_status="retrieved",
            extraction_method=extraction_method,
            text=text,
            content_sha256=full_hash,
            limitations=limitations,
        )

    async def fetch(self, url: str) -> SourceRetrievalResult:
        try:
            original_url = normalize_source_url(url)
        except UnsafeDestinationError:
            return self._inaccessible(
                url,
                "unsafe_destination",
                "The URL targets a non-public network address and was not fetched.",
            )
        except ValueError:
            return self._inaccessible(
                url,
                "invalid_url",
                "Only valid HTTP(S) URLs on standard ports can be retrieved.",
            )

        timeout = aiohttp.ClientTimeout(
            total=self.timeout_seconds,
            connect=min(self.timeout_seconds, 8.0),
            sock_read=min(self.timeout_seconds, 10.0),
        )
        connector = self.connector_factory(
            resolver=self.resolver_factory(),
            use_dns_cache=False,
            family=socket.AF_UNSPEC,
            limit=4,
            limit_per_host=2,
        )

        current_url = original_url
        try:
            async with self.session_factory(
                connector=connector,
                timeout=timeout,
                trust_env=False,
                headers={"User-Agent": "QundarResearch/0.1"},
            ) as session:
                for redirect_count in range(self.max_redirects + 1):
                    if self.respect_robots:
                        robots_error = await self._robots_error(session, current_url)
                        if robots_error == "robots_disallowed":
                            return self._inaccessible(
                                original_url,
                                "robots_disallowed",
                                "The site's robots.txt policy disallows automated retrieval of this URL.",
                                final_url=current_url,
                            )
                        if robots_error == "robots_unavailable":
                            return self._inaccessible(
                                original_url,
                                "robots_unavailable",
                                "Qundar could not safely retrieve the site's robots.txt policy, so it did not fetch the page.",
                                final_url=current_url,
                            )
                    async with session.get(
                        current_url,
                        allow_redirects=False,
                    ) as response:
                        if response.status in self.REDIRECT_STATUSES:
                            location = response.headers.get("Location")
                            if not location or redirect_count >= self.max_redirects:
                                return self._inaccessible(
                                    original_url,
                                    "redirect_limit",
                                    "The source redirected too many times or returned an invalid redirect.",
                                    final_url=current_url,
                                    http_status=response.status,
                                )
                            try:
                                current_url = normalize_source_url(
                                    urljoin(current_url, location)
                                )
                            except UnsafeDestinationError:
                                return self._inaccessible(
                                    original_url,
                                    "unsafe_redirect",
                                    "A redirect targeted a non-public network address and was blocked.",
                                    final_url=current_url,
                                    http_status=response.status,
                                )
                            except ValueError:
                                return self._inaccessible(
                                    original_url,
                                    "invalid_redirect",
                                    "The source returned an invalid or unsupported redirect.",
                                    final_url=current_url,
                                    http_status=response.status,
                                )
                            continue

                        if response.status in {401, 403, 407}:
                            return self._inaccessible(
                                original_url,
                                "access_restricted",
                                "The source requires access that Qundar cannot or will not bypass.",
                                final_url=current_url,
                                http_status=response.status,
                            )
                        if response.status in {404, 410}:
                            return self._inaccessible(
                                original_url,
                                "not_found",
                                "The source could not be found or is no longer available.",
                                final_url=current_url,
                                http_status=response.status,
                            )
                        if response.status == 429:
                            return self._inaccessible(
                                original_url,
                                "rate_limited",
                                "The source is temporarily rate-limiting retrieval.",
                                final_url=current_url,
                                http_status=response.status,
                            )
                        if response.status < 200 or response.status >= 300:
                            return self._inaccessible(
                                original_url,
                                "upstream_error",
                                "The source server did not return a successful response.",
                                final_url=current_url,
                                http_status=response.status,
                            )

                        content_type = (
                            response.headers.get("Content-Type", "")
                            .split(";", 1)[0]
                            .strip()
                            .lower()
                        )
                        if content_type not in self.ALLOWED_CONTENT_TYPES:
                            return self._inaccessible(
                                original_url,
                                "unsupported_content_type",
                                "The source returned a file type that Qundar does not currently extract.",
                                final_url=current_url,
                                http_status=response.status,
                                content_type=content_type or None,
                            )

                        body = await self._read_limited(response)
                        return self._parse_document(
                            original_url,
                            current_url,
                            content_type,
                            response.status,
                            body,
                            getattr(response, "charset", None),
                        )

        except PayloadTooLargeError:
            return self._inaccessible(
                original_url,
                "content_too_large",
                "The source exceeded Qundar's configured retrieval size limit.",
                final_url=current_url,
            )
        except UnsafeDestinationError:
            return self._inaccessible(
                original_url,
                "unsafe_destination",
                "The hostname resolved to a non-public network address and was not fetched.",
                final_url=current_url,
            )
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
            return self._inaccessible(
                original_url,
                "source_unavailable",
                "The source could not be retrieved safely or did not respond in time.",
                final_url=current_url,
            )

        return self._inaccessible(
            original_url,
            "redirect_limit",
            "The source exceeded the configured redirect limit.",
            final_url=current_url,
        )
