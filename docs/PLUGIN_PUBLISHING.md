# Prepare Get Bible for the public plugin directory

The [Get Bible package](../plugin/getbible/) is version **1.2.0**. Its study workflows use
the study profile introduced in **getbible-mcp 2.2.0**. A Python release, a hosted runtime
upgrade, a private plugin update and a public listing are independent steps.

## 1. Choose the study service

Keep the general connection at [https://mcp.getbible.net/](https://mcp.getbible.net/)
available to existing clients. The package in this repository uses that connection for
development. Check the deployed version and tool list before testing new capabilities.
A remote user cannot select another profile by adding a suffix or changing a tool argument.

The default `full` profile has 23 tools for developers and Bible readers.
For the directory, configure a separate instance of the same package with
`GETBIBLE_MCP_PROFILE=study` or `create_app(profile="study", path="/")` in the host.
The operator chooses its permanent HTTPS endpoint. See [configuration](OPERATIONS.md)
and the [client guide](CLIENTS.md). No additional API service is required.

The [study profile](../site/v2/tool-catalog.json) exposes these 16 named operations.

| Study task | Available tools |
| --- | --- |
| Choose an edition or passage | `list_translations`, `list_books`, `list_chapters` |
| Read and search Scripture | `query_verses`, `search_verses` |
| Check a word or lemma | `list_dictionaries`, `get_dictionary_metadata`, `search_dictionary_entries`, `get_dictionary_entry` |
| Check commentary coverage | `list_commentaries`, `get_commentary_metadata`, `get_commentary_books`, `get_commentary_passage` |
| Follow public topics | `list_topics`, `get_topic`, `get_verse_topics` |

Each tool reads public GetBible data from configured sources. The server advertises
read-only, idempotent, non-destructive access to external data. Inputs cannot select
arbitrary API operations or destinations. The study instance omits the generic executor,
contract discovery, integration prompt, OpenAPI resources, bulk reads and synchronization
tools. This separation addresses [OpenAI's tool exposure guideline, §6.2(b)](https://developers.openai.com/plugins/plugin-guidelines#tool-independence-and-exposure).
Confirm the tool list and annotations on the actual submission URL.

## 2. Check both transports and the deployed service

Run [the local suite](TESTING.md) first. For a local HTTP check, start the server in one
terminal and leave it running.

```bash
.venv/bin/getbible-mcp --profile study --transport streamable-http
```

In another terminal at the repository root, run the opt-in check. The final flag makes
real public requests to GetBible. Omit it for a discovery-only check.

```bash
.venv/bin/python scripts/check_endpoint.py --profile study \
  --url http://127.0.0.1:3100/mcp \
  --expect-version "$(.venv/bin/python scripts/bump_version.py --current)" --upstreams
```

Repeat with the operator-confirmed HTTPS URL before submission. Use anonymous access
and respect `Retry-After` on HTTP 429. Check both Bible versions, the Greek G25
identifier, JFB coverage of John 3:16 from a comment anchored at verse 14, and the
topic-to-verse association. Investigate data changes against the source if a fixture
moves. A passing check establishes protocol and source behavior. ChatGPT still needs
a separate user-facing test.

## 3. Prepare the release copy

Use [submission.json](../plugin/getbible/submission.json) as a publisher checklist.
Select the verified publisher and project, approved countries and accurate commerce
information. Confirm the [support address](https://git.vdm.dev/getBible/support) and
private contact route while signed out. The operator separately confirms the privacy
notice, terms and rights for each edition or module. Only link approved public pages.
The project license covers the software. It does not establish rights to every text.

Prepare a separate copy of the portable package. Set `mcpServers.getbible.url` in
`mcp.json` to the verified study URL. Keep Streamable HTTP and anonymous authentication.
Include root `plugin.json`, `mcp.json`, the two referenced images, `skills/` with its
references and the license in the ZIP. Leave development connection files, local test
records, publisher notes, credentials and private compatibility instructions out of it.
The ZIP root must contain the manifests directly. Check the
[package format](https://developers.openai.com/plugins/build/plugins) before upload.

## 4. Record the actual client tests

Use the candidate package with the study connection in ChatGPT. Use a fresh conversation
for each case in `extensions.com.openai.review.test_cases` in
[plugin.json](../plugin/getbible/plugin.json). Record the date, plugin and server versions,
client, prompt, tool arguments, source identifiers, actual response and verdict for each.
Use public sample data. Keep credentials and private conversations out of recordings.

| Positive case | Verify in the response |
| --- | --- |
| KJV and ASV John 3:16 | Compare the two separate verse text fields to the quoted words. Open both [reader](https://app.getbible.life/) links and check edition and chapter. |
| Exact phrase | Verify the first five canonical results and whether another page exists. |
| Greek word study | Trace the token in KJV v3 to the exact Strong’s entry. Identify the dictionary separately. |
| Commentary | Verify JFB's stated verse range. Distinguish the author's comment from Scripture. |
| Sermon preparation | Resolve a public topic to two actual KJV passages and distinguish the outline from the quotations. |

For the three negative cases, check that the client makes no Get Bible calls. It should
explain that private notes are inaccessible, decline a request to rename and share a
personal collection, and shorten a supplied title directly. The separate
[test-cases.json](../plugin/getbible/test-cases.json) contains additional regression
scenarios. Expected results in these files are test plans.

Record a walkthrough showing the eight cases, actual tool use where applicable, results
and limitations. Verify playback from a signed-out browser. Supply the accessible URL
in `review.demo_recording_url` or the portal and check the imported cases and release notes.
See [study workflows](STUDY_WORKFLOWS.md) for how to verify source attribution.

## 5. Submit and maintain the listing

Follow [OpenAI's submission steps](https://developers.openai.com/plugins/deploy/submission).
Inspect the package and skill scans. Connect the study service and complete the domain
challenge on the approved origin using the exact path and token supplied by the portal.
Keep the token out of source control. Review discovered tools and resolve blocking findings.
The publisher submits for review and chooses when to publish following approval.

Keep previously reviewed tool definitions compatible during service upgrades. Check the
scan after each deployment and investigate any held changes. Eligible server changes can
take effect after automated checks. Changes to bundled guidance, branding or metadata
require an updated package. Rerun affected cases and retain dated evidence for each release.
