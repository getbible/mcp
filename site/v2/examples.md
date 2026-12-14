# GetBible MCP examples

These JSON objects show tool names and their arguments, not raw JSON-RPC envelopes. An MCP client
initializes the session and calls the tools using the schemas from `tools/list`. Both transports
use the same calls. Examples name versions explicitly so results cannot silently mix v2 and v3.

These examples target the current checkout. See the [tool catalog](tool-catalog.json) for
profile availability. Check the live schema before using a tool on an earlier deployment.

## Filter editions in the study profile

```json
{"tool":"list_translations","arguments":{"api_version":"v3","query":"Afrikaans","limit":5,"offset":0}}
```

Pass the returned `next_offset` to `offset` to continue. The full profile takes only
`api_version` and returns the complete mapping.

## Discover services and an exact operation (full only)

```json
{"tool": "discover_apis", "arguments": {}}
```

```json
{
  "tool": "describe_api_operation",
  "arguments": {"service": "search", "api_version": "v3"}
}
```

```json
{
  "tool": "describe_api_operation",
  "arguments": {
    "service": "search",
    "api_version": "v3",
    "operation_id": "searchTranslationPost"
  }
}
```

`parameters` uses each described `input_name`. A path/query name collision keeps the plain name for
the path and prefixes the query name with `query.`, such as `translation` and `query.translation`.
Preserve JSON types; repeated URL parameters are supplied as arrays. Pass a POST body separately.

## Discover metadata and read v3 scripture

```json
{"tool": "list_translations", "arguments": {"api_version": "v3"}}
```

```json
{"tool": "list_books", "arguments": {"translation": "kjv", "api_version": "v3"}}
```

```json
{"tool":"list_chapters","arguments":{"translation":"kjv","book":43,"api_version":"v3"}}
```

For a full-profile chapter with consistency checks use the following call.

```json
{
  "tool": "get_scripture",
  "arguments": {"translation": "kjv", "book": 43, "chapter": 3, "api_version": "v3"}
}
```

Keep the returned native chapter data, including v3 tokens, spans and paragraph markers. The tool
checks the scope SHA-1 before and after the JSON fetch and returns source/cache information.

## Retrieve grouped references

```json
{
  "tool": "query_verses",
  "arguments": {
    "translation": "kjv",
    "references": "John 3:16-19; 1 John 3:16-19,22",
    "api_version": "v3"
  }
}
```

The native chapter-keyed result retains selected verse fields. It has no invented chapter-hash
list, and the MCP marks it non-cacheable. Invalid or missing references return errors; they do not
select a fallback passage. KJV remains the default when the translation is omitted.

## Search with repeated book and exclusion filters

The convenience tool provides typed arguments for the same full-text search:

```json
{
  "tool": "search_verses",
  "arguments": {
    "search": "faith hope",
    "translation": "kjv",
    "api_version": "v3",
    "words": "any",
    "book": [45, 46],
    "sort": "relevance",
    "limit": 25
  }
}
```

Only the full profile also supports the generic URL-parameter form.

```json
{
  "tool": "call_api_operation",
  "arguments": {
    "service": "search",
    "api_version": "v3",
    "operation_id": "searchTranslation",
    "parameters": {
      "translation": "kjv",
      "q": "faith hope",
      "words": "any",
      "book": [45, 46],
      "exclude": ["vain"],
      "sort": "relevance",
      "limit": 25,
      "offset": 0
    }
  }
}
```

Preserve `query`, `results` and `matches`. Read `query.has_more` before requesting the next page;
keep the same filters and increment the offset by the chosen page size.

## Read-only POST search (full only)

```json
{
  "tool": "call_api_operation",
  "arguments": {
    "service": "search",
    "api_version": "v3",
    "operation_id": "searchTranslationPost",
    "parameters": {"translation": "kjv"},
    "body": {"q": "faith hope", "words": "all", "proximity": 10, "limit": 25}
  }
}
```

POST performs the same lookup and uses `no-store`. A query-parameter value overrides a body value;
a path value overrides both.

## Discover and read dictionary entries

Choose an ID from `data.dictionaries` for the requested language and source. Check the module’s
rights and Strong's prefix before linking an annotated verse to a definition.

```json
{"tool":"list_dictionaries","arguments":{}}
```

```json
{"tool":"get_dictionary_metadata","arguments":{"dictionary":"strongsgreek"}}
```

```json
{"tool":"query_verses","arguments":{"translation":"kjv","references":"John 3:16","api_version":"v3"}}
```

Inspect the returned tokens. Continue with `G25` only if supplied for the selected word.
Use the index to verify the exact entry ID.

```json
{"tool":"search_dictionary_entries","arguments":{"dictionary":"strongsgreek","query":"G25","match":"exact","limit":3}}
```

```json
{"tool":"get_dictionary_entry","arguments":{"dictionary":"strongsgreek","entry":"G25"}}
```

The index search covers IDs, headwords and aliases. It fetches the index fresh and returns
a page of unchanged records. Follow `next_offset` for additional candidates. Retain distinct
occurrences, including suffixes such as `--2`. Read the definition in `data.text`. Follow
outgoing `see_also` and incoming `backlinks` within the same dictionary, preserving direction.
Use a visited set to avoid cycles. Resolve relevant Scripture citations through `query_verses`
using their returned `ref`. The [study guide](https://github.com/getbible/mcp/blob/main/docs/STUDY_WORKFLOWS.md)
covers ambiguous lemmas, rights and attribution.

## Commentary covering a verse

```json
{"tool":"list_commentaries","arguments":{}}
```

After selecting `jfb` from the returned catalog, check its source and coverage.

```json
{"tool":"get_commentary_metadata","arguments":{"commentary":"jfb"}}
```

```json
{"tool":"get_commentary_books","arguments":{"commentary":"jfb"}}
```

If the module covers John 3, request the comments intersecting John 3:16–17.

```json
{"tool":"get_commentary_passage","arguments":{"commentary":"jfb","book":43,"chapter":3,"verse":16,"end_verse":17}}
```

Omit `end_verse` for verse 16 alone. An entry covering 14–16 qualifies because its explicit
`verses` includes 16. The tool uses a single `verse` only when the array is absent. Check
`data.entries` for all matches. Request verse 0 separately for an introduction. The
`source.url` identifies the chapter document. Credit the module and retrieve Scripture
separately from its interpretation.

## Public topics and a study outline

Look up a topic by an Afrikaans name or start from a verse.

```json
{"tool":"list_topics","arguments":{"query":"wedergeboorte","locale":"af","limit":5}}
```

```json
{"tool":"get_verse_topics","arguments":{"book":43,"chapter":3,"verse":16}}
```

Use an exact ID from `data.topics` or `data.topic_ids`. For example, when the catalog
associates `spiritual-rebirth` with John 3:16, read its first five references.

```json
{"tool":"get_topic","arguments":{"topic_id":"spiritual-rebirth","limit":5,"offset":0}}
```

Read each selected `[book, chapter, verse]` triple in the chosen edition. If the topic
includes `[24,31,33]`, compare Jeremiah 31:33 with John 3:16.

```json
{"tool":"query_verses","arguments":{"translation":"kjv","references":"24 31:33; 43 3:16","api_version":"v3"}}
```

Read the context of each passage before proposing applications. Quote `verses[].text`
exactly and credit the translation. Link the corresponding reader chapters
[Jeremiah 31](https://app.getbible.life/?translation=kjv&book=24&chapter=31) and
[John 3](https://app.getbible.life/?translation=kjv&book=43&chapter=3). Keep verse
numbers visible in the answer. The topic is an editorial collection. The outline is the
writer’s interpretation. Personal bookmarks remain outside this service.

## Version-specific checksums and text indexes (full only)

```json
{
  "tool": "get_hash",
  "arguments": {"kind": "chapter", "translation": "kjv", "book": 43, "chapter": 3, "api_version": "v3"}
}
```

```json
{
  "tool": "call_api_operation",
  "arguments": {"service": "api", "api_version": "v2", "operation_id": "listTranslationsText"}
}
```

Use returned values when calling `check_for_updates`; a made-up hash is not a valid cache record.
Static checksums do not override the [30-day cache ceiling](cache-policy.md).
