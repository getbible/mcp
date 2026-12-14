"""Individually callable dictionary and commentary reads over the fixed v1 contracts."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from getbible_mcp.client import GetBibleClient, InvalidRequestError, UpstreamError
from getbible_mcp.models import ApiResult

ModuleID = Annotated[str, Field(min_length=1, description="Exact module ID from the catalog.")]
Verse = Annotated[int, Field(ge=0, strict=True)]


class CommentaryPassage(ApiResult):
    """A selection from one chapter. Source and freshness describe the upstream chapter."""

    verse: int
    end_verse: int


def _checked(result: ApiResult, kind: str, **identity: str | int) -> ApiResult:
    """Reject wrong documents, including a module index returned in place of an entry."""
    data = result.data
    if (
        not isinstance(data, dict)
        or data.get("schema") != f"getbible-{kind}-v1"
        or any(
            type(data.get(key)) is not type(value) or data[key] != value
            for key, value in identity.items()
        )
    ):
        raise UpstreamError(f"GetBible did not return the requested {kind} document")
    return result


def _passage_entries(document: dict[str, Any], first: int, last: int) -> list[dict[str, Any]]:
    """Select each matching entry once, retaining source order, verse sets and citations."""
    entries = document.get("entries")
    if not isinstance(entries, list):
        raise UpstreamError("Missing commentary entries")
    selected = []
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or entry.get("book") != document["book"]
            or entry.get("chapter") != document["chapter"]
            or type(entry.get("verse")) is not int
            or entry["verse"] < 0
            or not isinstance(entry.get("text"), str)
        ):
            raise UpstreamError("Invalid commentary entry for this chapter")

        # A range may start before the selected verse or contain gaps.
        covered = entry.get("verses", [entry["verse"]])
        if (
            not isinstance(covered, list)
            or not covered
            or any(type(n) is not int or n < 0 for n in covered)
        ):
            raise UpstreamError("Invalid commentary verse coverage")
        if any(first <= n <= last for n in covered):
            selected.append(entry)
    return selected


def register_study_tools(
    server: MCPServer[Any], client: GetBibleClient, annotations: ToolAnnotations
) -> None:
    """Register fixed reviewable operations for both general and study clients."""

    @server.tool(title="List Bible dictionaries", annotations=annotations)
    async def list_dictionaries() -> ApiResult:
        """Find published dictionaries by ID, language, license and Strong's prefix."""
        result = await client.call_api_operation("dictionaries", "v1", "listDictionaries")
        return _checked(result, "dictionaries-catalog")

    @server.tool(title="Read dictionary metadata", annotations=annotations)
    async def get_dictionary_metadata(dictionary: ModuleID) -> ApiResult:
        """Get one dictionary's provenance, attribution, license and reference conventions."""
        result = await client.call_api_operation(
            "dictionaries", "v1", "getDictionaryMetadata", {"dictionary": dictionary}
        )
        return _checked(result, "dictionary-metadata", id=dictionary)

    @server.tool(title="Read a Bible dictionary entry", annotations=annotations)
    async def get_dictionary_entry(
        dictionary: ModuleID,
        entry: Annotated[str, Field(min_length=1, description="Exact entry ID, including suffix.")],
    ) -> ApiResult:
        """Read a definition, its citations and related links using the published entry ID.

        Preserve case, leading zeros and occurrence suffixes such as H0430 or G3056--2.
        """
        if entry in {"index", "metadata"}:
            raise InvalidRequestError("Use a dictionary entry ID instead of a document name")
        result = await client.call_api_operation(
            "dictionaries", "v1", "getDictionaryEntry", {"dictionary": dictionary, "entry": entry}
        )
        return _checked(result, "dictionary-entry", dictionary=dictionary, id=entry)

    @server.tool(title="List Bible commentaries", annotations=annotations)
    async def list_commentaries() -> ApiResult:
        """Find published commentary IDs, titles, languages, licenses and coverage counts."""
        result = await client.call_api_operation("commentaries", "v1", "listCommentaries")
        return _checked(result, "commentaries-catalog")

    @server.tool(title="Read commentary metadata", annotations=annotations)
    async def get_commentary_metadata(commentary: ModuleID) -> ApiResult:
        """Get one commentary's provenance, attribution, license and versification."""
        result = await client.call_api_operation(
            "commentaries", "v1", "getCommentaryMetadata", {"commentary": commentary}
        )
        return _checked(result, "commentary-metadata", id=commentary)

    @server.tool(title="Check Bible commentary coverage", annotations=annotations)
    async def get_commentary_books(commentary: ModuleID) -> ApiResult:
        """List the exact books and chapters covered by a commentary, including introductions."""
        result = await client.call_api_operation(
            "commentaries", "v1", "getCommentaryBooks", {"commentary": commentary}
        )
        return _checked(result, "commentary-books", commentary=commentary)

    @server.tool(title="Read commentary on a passage", annotations=annotations)
    async def get_commentary_passage(
        commentary: ModuleID,
        book: Annotated[int, Field(ge=1, le=83, strict=True)],
        chapter: Annotated[int, Field(ge=0, strict=True)],
        verse: Verse,
        end_verse: Verse | None = None,
    ) -> CommentaryPassage:
        """Read comments overlapping a verse or inclusive range within a single chapter.

        Use verse 0 alone for an introduction, with chapter 0 for a book introduction.
        Empty entries mean no published coverage for the selection. Cite the commentary
        separately from Scripture. The source URL refers to the complete chapter.
        """
        last = verse if end_verse is None else end_verse
        if last < verse:
            raise InvalidRequestError("end_verse must be at least verse")
        if (chapter == 0 or verse == 0) and last != 0:
            raise InvalidRequestError("Request introductions separately using verse 0")

        result = await client.call_api_operation(
            "commentaries",
            "v1",
            "getCommentaryChapter",
            {"commentary": commentary, "book": book, "chapter": chapter},
        )
        _checked(result, "commentary-chapter", commentary=commentary, book=book, chapter=chapter)
        entries = _passage_entries(result.data, verse, last)
        return CommentaryPassage(
            verse=verse,
            end_verse=last,
            operation_id=result.operation_id,
            data={**result.data, "entries": entries},
            source=result.source,
            cache=result.cache,
        )
