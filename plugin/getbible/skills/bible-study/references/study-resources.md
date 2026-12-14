# Study resources

Use the tools advertised by the connected server. Bible text defaults to v3. Dictionaries,
commentaries and public topics use v1 independently of the Bible version. A successful response
includes its source and cache guidance. Never treat a failed, partial or truncated lookup as proof
of absence. Keep personal context out of lookup arguments.

## Dictionaries

1. Use `list_dictionaries` and select a published module by ID, language and subject. Check
   `get_dictionary_metadata(dictionary)` for attribution, rights, provenance and Strong's prefix.
2. For a word study, inspect the actual v3 tokens in `query_verses`. Keep all candidate lemma IDs.
   Never derive a Greek or Hebrew identifier from a translated word alone.
3. Use `search_dictionary_entries(dictionary, query, match="exact")` to resolve headwords,
   aliases and exact IDs. Consider prefix or substring candidates only when helpful. Follow
   `next_offset` for additional matches. This index covers labels and IDs, not definition text.
4. Use `get_dictionary_entry(dictionary, entry)` with the published ID. Preserve leading zeros,
   case and occurrence suffixes. Distinguish the source definition from its application to the
   passage. Follow relevant links within the same dictionary, keeping backlinks separate from
   outgoing links. Cite the module and entry URL. An absent match is specific to this module.

## Commentaries

Use `list_commentaries`, `get_commentary_metadata(commentary)` and
`get_commentary_books(commentary)` for selection, attribution and coverage. Call
`get_commentary_passage(commentary, book, chapter, verse, end_verse)` once per chapter,
omitting the inclusive end for one verse. The returned entries include overlapping comments
anchored earlier. Report their stated verse sets. Keep book introductions (chapter and verse 0)
and chapter introductions (verse 0) separate from verse comments. An empty entries array means
the source has no explicit coverage for that selection. Cite its own chapter URL and any other
authors separately. Retrieve Scripture independently.

## Public topics

Use `list_topics` to search labels, aliases and IDs. Supply a locale when helpful and retain
English names where a translation is missing. Use `get_verse_topics(book, chapter, verse)` for
an exact verse association. Its `data.topic_ids` are public editorial labels. The topic catalogue
uses book numbers 1 through 66. An empty association does not establish whether a verse exists.

Read each selected `get_topic(topic_id)` and follow `next_offset` for additional pages.
Resolve the returned `data.verses` triples of book, chapter and verse with `query_verses`.
For example, after verifying the coordinates, use `43 3:16` across languages. Verify each source
in context and mention whether the selection is partial. Keep editorial links distinct from
Scripture and any proposed sermon application.
