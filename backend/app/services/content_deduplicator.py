import hashlib
import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.models.evidence import SourceRelationship
from app.models.sources import ResearchedSource


TOKEN_PATTERN = re.compile(r"\w+", re.UNICODE)


@dataclass
class DeduplicationResult:
    source_ids: list[str]
    content_group_ids: dict[str, str]
    duplicate_of: dict[str, str]
    relationships: list[SourceRelationship]


class ContentDeduplicator:
    """Find repeated content without treating hostname diversity as independence."""

    def __init__(
        self,
        shingle_size: int = 5,
        minimum_tokens_for_near_match: int = 80,
        maximum_hamming_distance: int = 4,
    ) -> None:
        self.shingle_size = max(3, min(shingle_size, 8))
        self.minimum_tokens = max(40, minimum_tokens_for_near_match)
        self.maximum_hamming_distance = max(0, min(maximum_hamming_distance, 12))

    @staticmethod
    def source_id(source: ResearchedSource) -> str:
        identity = source.retrieval.final_url or source.search_url
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def _tokens(text: str) -> list[str]:
        normalized = unicodedata.normalize("NFKC", text).casefold()
        return TOKEN_PATTERN.findall(normalized)

    def _simhash(self, tokens: list[str]) -> int:
        shingles = {
            " ".join(tokens[index : index + self.shingle_size])
            for index in range(len(tokens) - self.shingle_size + 1)
        }
        weights = [0] * 64
        for shingle in shingles:
            digest = hashlib.blake2b(shingle.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            for bit in range(64):
                weights[bit] += 1 if value & (1 << bit) else -1
        result = 0
        for bit, weight in enumerate(weights):
            if weight >= 0:
                result |= 1 << bit
        return result

    @staticmethod
    def _canonical(source: ResearchedSource) -> str | None:
        value = source.retrieval.canonical_url
        if not value:
            return None
        parsed = urlsplit(value)
        if not parsed.scheme or not parsed.hostname:
            return None
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{parsed.path or '/'}?{parsed.query}"

    def cluster(self, sources: list[ResearchedSource]) -> DeduplicationResult:
        base_ids = [self.source_id(source) for source in sources]
        occurrences: dict[str, int] = {}
        source_ids = []
        for base_id in base_ids:
            occurrences[base_id] = occurrences.get(base_id, 0) + 1
            source_ids.append(
                base_id if occurrences[base_id] == 1 else f"{base_id}-{occurrences[base_id]}"
            )
        parent = {source_id: source_id for source_id in source_ids}

        def find(source_id: str) -> str:
            while parent[source_id] != source_id:
                parent[source_id] = parent[parent[source_id]]
                source_id = parent[source_id]
            return source_id

        def union(left: str, right: str) -> None:
            root_left, root_right = find(left), find(right)
            if root_left != root_right:
                parent[root_right] = root_left

        relationships: list[SourceRelationship] = []
        duplicate_of: dict[str, str] = {}
        fingerprints: list[tuple[str, str, int | None, int]] = []
        canonicals: dict[str, str] = {}

        for source, source_id in zip(sources, source_ids):
            text = source.retrieval.text
            tokens = self._tokens(text)
            content_hash = source.retrieval.content_sha256 or hashlib.sha256(
                " ".join(tokens).encode("utf-8")
            ).hexdigest()
            simhash = (
                self._simhash(tokens)
                if len(tokens) >= self.minimum_tokens
                else None
            )
            fingerprints.append((source_id, content_hash, simhash, len(tokens)))

            canonical = self._canonical(source)
            if canonical and canonical in canonicals:
                previous_id = canonicals[canonical]
                if previous_id != source_id:
                    relationships.append(
                        SourceRelationship(
                            source_ids=[previous_id, source_id],
                            relationship="same_canonical_url",
                            basis="Both pages declare the same canonical URL; this is not proof of identical content.",
                        )
                    )
            elif canonical:
                canonicals[canonical] = source_id

        for left_index in range(len(fingerprints)):
            left_id, left_hash, left_simhash, left_tokens = fingerprints[left_index]
            for right_index in range(left_index + 1, len(fingerprints)):
                right_id, right_hash, right_simhash, right_tokens = fingerprints[right_index]
                if left_id == right_id:
                    continue
                if left_hash == right_hash:
                    relationship = SourceRelationship(
                        source_ids=[left_id, right_id],
                        relationship="exact_duplicate",
                        content_similarity=1.0,
                        basis="The normalised extracted content hashes match.",
                    )
                    relationships.append(relationship)
                    union(left_id, right_id)
                    duplicate_of.setdefault(right_id, left_id)
                    continue
                if (
                    left_simhash is not None
                    and right_simhash is not None
                    and min(left_tokens, right_tokens) >= self.minimum_tokens
                ):
                    distance = (left_simhash ^ right_simhash).bit_count()
                    if distance <= self.maximum_hamming_distance:
                        similarity = (64 - distance) / 64
                        relationships.append(
                            SourceRelationship(
                                source_ids=[left_id, right_id],
                                relationship="near_duplicate",
                                content_similarity=similarity,
                                basis="The pages have highly similar five-word-shingle fingerprints.",
                            )
                        )
                        union(left_id, right_id)
                        duplicate_of.setdefault(right_id, left_id)

        grouped: dict[str, list[str]] = {}
        for source_id in source_ids:
            grouped.setdefault(find(source_id), []).append(source_id)

        content_group_ids: dict[str, str] = {}
        for members in grouped.values():
            group_seed = ":".join(sorted(members))
            group_id = hashlib.sha256(group_seed.encode("utf-8")).hexdigest()[:16]
            for member in members:
                content_group_ids[member] = group_id

        return DeduplicationResult(
            source_ids=source_ids,
            content_group_ids=content_group_ids,
            duplicate_of=duplicate_of,
            relationships=relationships,
        )
