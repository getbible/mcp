"""Strict structured inputs and outputs for MCP tools."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ScopeKind = Literal["translation", "book", "chapter"]
ManifestKind = Literal["all_translations", "translation", "book"]
BibleVersion = Literal["v2", "v3"]
ApiVersion = Literal["v1", "v2", "v3"]
ServiceName = Literal["api", "query", "search", "dictionaries", "commentaries", "bookmarks"]
DictionaryMatch = Literal["exact", "prefix", "contains"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ScopeSpec(StrictModel):
    kind: ScopeKind
    translation: str = Field(min_length=1, max_length=64)
    api_version: BibleVersion = "v3"
    book: int | None = Field(default=None, ge=1, le=281474977710655)
    chapter: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def validate_scope(self) -> ScopeSpec:
        if self.api_version == "v2" and self.book is not None and self.book > 89:
            raise ValueError("V2 book numbers must be between 1 and 89")
        if self.kind == "translation" and (self.book is not None or self.chapter is not None):
            raise ValueError("translation scope must not include book or chapter")
        if self.kind == "book" and (self.book is None or self.chapter is not None):
            raise ValueError("book scope requires book and must not include chapter")
        if self.kind == "chapter" and (self.book is None or self.chapter is None):
            raise ValueError("chapter scope requires book and chapter")
        return self


class HashWatch(ScopeSpec):
    current_hash: str = Field(min_length=1, max_length=128)

    @field_validator("current_hash")
    @classmethod
    def normalize_hash(cls, value: str) -> str:
        return value.strip().lower()


class SourceInfo(StrictModel):
    url: str
    fetched_at: datetime
    api_version: ApiVersion
    service: ServiceName
    status_code: int = Field(default=200, ge=100, le=599)
    headers: dict[str, str] = Field(default_factory=dict)


class CacheAdvice(StrictModel):
    """Consumer guidance only: this MCP never stores upstream responses."""

    cacheable: bool
    recommended: bool
    max_retention_seconds: int = 30 * 24 * 60 * 60
    remaining_ttl_seconds: int = Field(ge=0)
    expires_at: datetime
    hash_validation_required: bool
    policy: str


class ApiResult(StrictModel):
    """Native upstream data with provenance and a separate cache contract."""

    operation_id: str
    data: Any
    source: SourceInfo
    cache: CacheAdvice


class DictionarySearchResult(StrictModel):
    """A bounded selection of unchanged records from a freshly fetched dictionary index."""

    dictionary: str
    query: str
    match: DictionaryMatch
    entries: list[dict[str, Any]] = Field(max_length=100)
    total: int = Field(ge=0)
    count: int = Field(ge=0, le=100)
    offset: int = Field(ge=0)
    next_offset: int | None = Field(default=None, ge=0)
    source: SourceInfo
    cache: CacheAdvice


class MappingResult(StrictModel):
    data: Any
    source: SourceInfo
    hash_guidance: str
    cache: CacheAdvice | None = None


class HashResult(StrictModel):
    scope: ScopeSpec
    hash: str
    source: SourceInfo
    cache: CacheAdvice | None = None
    meaning: str = (
        "Published SHA-1 checksum and version token; a change means cached content is stale. "
        "Reading the token does not itself verify downloaded scripture bytes."
    )


class ScriptureResult(StrictModel):
    scope: ScopeSpec
    data: Any
    hash: str
    source: SourceInfo
    hash_source_url: str
    consistency_checked: bool
    consistency_retries: int
    cache_policy: str
    cache: CacheAdvice | None = None


class QueryResult(StrictModel):
    translation: str
    references: str
    data: Any
    source: SourceInfo
    cache: CacheAdvice


class ManifestResult(StrictModel):
    kind: ManifestKind
    translation: str | None
    book: int | None
    data: Any
    source: SourceInfo
    cache_policy: str
    cache: CacheAdvice | None = None


class UpdateItem(StrictModel):
    scope: ScopeSpec
    previous_hash: str
    current_hash: str
    changed: bool
    required_action: str
    hash_source_url: str


class UpdateCheckResult(StrictModel):
    checked_at: datetime
    changed_count: int
    unchanged_count: int
    results: list[UpdateItem]
    policy: str


class TranslationPage(MappingResult):
    """Filtered translation catalog preserving source, expiry and original edition records."""

    data: dict[str, dict[str, Any]]
    total: int
    count: int
    offset: int
    next_offset: int | None

    @classmethod
    def select(
        cls, catalog: MappingResult, query: str | None, limit: int, offset: int
    ) -> TranslationPage:
        needle = query.strip().casefold() if query is not None else ""
        if query is not None and not needle:
            raise ValueError("Enter a translation name, language or code")
        if not isinstance(catalog.data, dict):
            raise ValueError("Expected a translation catalog")
        matches = []
        for code, item in catalog.data.items():
            if not isinstance(item, dict):
                raise ValueError("Invalid translation record")
            fields = (
                code,
                item.get("abbreviation"),
                item.get("language"),
                item.get("lang"),
                item.get("translation"),
            )
            if any(isinstance(field, str) and needle in field.casefold() for field in fields):
                matches.append((code, item))
        page = dict(matches[offset : offset + limit])
        following = offset + len(page)
        return cls(
            data=page,
            total=len(matches),
            count=len(page),
            offset=offset,
            next_offset=following if following < len(matches) else None,
            source=catalog.source,
            cache=catalog.cache,
            hash_guidance=catalog.hash_guidance,
        )
