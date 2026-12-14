"""Read-only, paged views of public bookmark topics and verse associations."""

from __future__ import annotations

import unicodedata
from typing import Annotated, Any, TypeVar

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from getbible_mcp.client import GetBibleClient, InvalidRequestError
from getbible_mcp.models import ApiResult, CacheAdvice, SourceInfo, StrictModel

TopicId = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)]
Locale = Annotated[str, Field(pattern=r"^[a-z]{2,3}(?:-[a-z0-9]{2,8})*$", max_length=16)]
Book = Annotated[int, Field(strict=True, ge=1, le=66)]
Chapter = Annotated[int, Field(strict=True, ge=1, le=150)]
Verse = Annotated[int, Field(strict=True, ge=1, le=2000)]
Limit = Annotated[int, Field(strict=True, ge=1, le=100)]
Offset = Annotated[int, Field(strict=True, ge=0)]
Label = Annotated[str, Field(min_length=1, max_length=120)]


class _Document(BaseModel):
    """Retain native fields when returning a selected page of a v1 document."""

    model_config = ConfigDict(extra="allow")
    schema_version: Annotated[int, Field(strict=True, ge=1, le=1)]


class _TopicFields(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True)
    id: TopicId
    name: Label
    color: str
    aliases: list[Label]
    default: bool


class _Summary(_TopicFields):
    verses: int = Field(ge=0)


class _Topics(_Document):
    topics: list[_Summary]


class _Topic(_Document, _TopicFields):
    names: dict[Locale, Label]
    verses: list[Annotated[tuple[Book, Chapter, Verse], Field(strict=False)]]


class _Translations(_Document):
    locale: Locale
    topics: dict[TopicId, Label]


class _Associations(_Document):
    book: Book
    chapter: Chapter
    verses: dict[
        Annotated[str, Field(pattern=r"^[1-9][0-9]{0,3}$")],
        Annotated[list[TopicId], Field(min_length=1)],
    ]


class _Page(ApiResult):
    total: int
    count: int
    offset: int
    next_offset: int | None


class TopicListResult(_Page):
    data: _Topics
    locale: Locale | None
    localized_names: dict[TopicId, Label]
    locale_source: SourceInfo | None
    locale_cache: CacheAdvice | None


class TopicResult(_Page):
    data: _Topic


class _VerseTopics(StrictModel):
    book: Book
    chapter: Chapter
    verse: Verse
    topic_ids: list[TopicId]


class VerseTopicsResult(ApiResult):
    data: _VerseTopics


Document = TypeVar("Document", bound=_Document)


def _read(result: ApiResult, model: type[Document], **expected: str | int) -> Document:
    """Reject malformed or mismatched responses before filtering or applying a page."""
    try:
        document = model.model_validate(result.data)
        if all(getattr(document, field) == value for field, value in expected.items()):
            return document
    except ValidationError:
        pass
    raise GetBibleClient._response_error(
        f"Invalid or mismatched public topic document for {result.operation_id}",
        result.source,
        result.operation_id,
    )


def _fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def register_topic_tools(
    server: MCPServer[Any], client: GetBibleClient, annotations: ToolAnnotations
) -> None:
    """Register fixed GET operations for public topic data."""

    @server.tool(title="Find public Bible topics", annotations=annotations)
    async def list_topics(
        query: Annotated[str, Field(min_length=1, max_length=120)] | None = None,
        locale: Locale | None = None,
        limit: Limit = 20,
        offset: Offset = 0,
    ) -> TopicListResult:
        """List public topics with IDs and verse counts, optionally filtering by substring.

        Matches IDs, English names, aliases and available names in the requested locale
        without regard to case. A missing localized name leaves the English name available.
        Use next_offset to continue. Apply both cache and locale_cache to localized pages.
        """
        term = _fold(query.strip()) if query is not None else ""
        if query is not None and not term:
            raise InvalidRequestError("query must contain a non-whitespace character")
        result = await client.call_api_operation("bookmarks", "v1", "getTopics")
        catalog = _read(result, _Topics)
        names: dict[str, str] = {}
        translation = None
        if locale is not None:
            translation = await client.call_api_operation(
                "bookmarks", "v1", "getLocale", {"locale": locale}
            )
            names = _read(translation, _Translations, locale=locale).topics

        matches = [
            item
            for item in catalog.topics
            if not term
            or any(
                term in _fold(value)
                for value in (item.id, item.name, *item.aliases, names.get(item.id, ""))
            )
        ]
        page = matches[offset : offset + limit]
        end = offset + len(page)
        return TopicListResult(
            operation_id=result.operation_id,
            data=catalog.model_copy(update={"topics": page}),
            total=len(matches),
            count=len(page),
            offset=offset,
            next_offset=end if end < len(matches) else None,
            source=result.source,
            cache=result.cache,
            locale=locale,
            localized_names={item.id: names[item.id] for item in page if item.id in names},
            locale_source=translation.source if translation else None,
            locale_cache=translation.cache if translation else None,
        )

    @server.tool(title="Read a public Bible topic", annotations=annotations)
    async def get_topic(topic_id: TopicId, limit: Limit = 20, offset: Offset = 0) -> TopicResult:
        """Read one exact topic ID and a page of [book, chapter, verse] coordinates.

        The coordinates are editorial associations independent of the Bible translation.
        Look up Scripture separately in the chosen edition. Use next_offset to continue.
        """
        result = await client.call_api_operation("bookmarks", "v1", "getTopic", {"id": topic_id})
        topic = _read(result, _Topic, id=topic_id)
        page = topic.verses[offset : offset + limit]
        end = offset + len(page)
        return TopicResult(
            operation_id=result.operation_id,
            data=topic.model_copy(update={"verses": page}),
            total=len(topic.verses),
            count=len(page),
            offset=offset,
            next_offset=end if end < len(topic.verses) else None,
            source=result.source,
            cache=result.cache,
        )

    @server.tool(title="Find public topics for a verse", annotations=annotations)
    async def get_verse_topics(book: Book, chapter: Chapter, verse: Verse) -> VerseTopicsResult:
        """Return public topic IDs for one verse in the 66-book bookmark catalog.

        An empty list means no association is published for this verse in the chapter.
        This lookup cannot access private bookmarks or verify a verse in a given edition.
        """
        result = await client.call_api_operation(
            "bookmarks", "v1", "getChapter", {"book": book, "chapter": chapter}
        )
        document = _read(result, _Associations, book=book, chapter=chapter)
        return VerseTopicsResult(
            operation_id=result.operation_id,
            data=_VerseTopics(
                book=book,
                chapter=chapter,
                verse=verse,
                topic_ids=document.verses.get(str(verse), []),
            ),
            source=result.source,
            cache=result.cache,
        )
