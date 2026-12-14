# GetBible MCP

<!-- mcp-name: net.getbible/mcp -->

[![test](https://github.com/getbible/mcp/actions/workflows/test.yml/badge.svg)](https://github.com/getbible/mcp/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/getbible-mcp.svg)](https://pypi.org/project/getbible-mcp/)
[![License: GPL v2+](https://img.shields.io/badge/license-GPL--2.0--or--later-blue.svg)](LICENSE)

**Project and API documentation:** [getBible.net](https://getBible.net) ·
**MCP usage guide:** [getBible.net/mcp](https://getBible.net/mcp).

Read-only Model Context Protocol access to all nine GetBible API contracts over both standard MCP
transports:

- **Streamable HTTP** at the official endpoint [https://mcp.getbible.net/](https://mcp.getbible.net/), or another host's MCP URL
- **stdio** for developers who install the package and let an AI client launch it locally

Choose **study** for Bible reading, translation comparison, word studies, commentary and public
topics. The default **full** profile also supports developer workflows across the complete
GetBible API. Each profile exposes the same capabilities over both transports. Scripture tools
default to v3 and accept `api_version: "v2"`. Dictionaries, commentaries and public topics use v1.

## Connect to the official endpoint

**GetBible's official MCP endpoint is [https://mcp.getbible.net/](https://mcp.getbible.net/).**
Add that exact URL to your AI application's remote MCP connections and select **Streamable HTTP**.
The domain root is the protocol endpoint; do not append `/mcp` or an API version.
The [MCP usage page](https://getBible.net/mcp) explains how to connect and use the service.

Use `tools/list` to check the connected server. A package release and its deployment happen
independently. An older server can still offer the original 13 tools. The host chooses the
profile when starting the server. Changing a remote URL suffix or a tool argument cannot
switch profiles.

Public access is free and needs no account or token. It uses the same default anonymous traffic
limits as GetBible search. Excess traffic receives HTTP `429`; honor `Retry-After` and reduce your
request rate. To request a token for MCP or another GetBible endpoint, contact the GetBible
administrators. See the [access policy](site/v2/usage-policy.md) for limits and
[client guide](docs/CLIENTS.md) for connection and token instructions.

You can also connect to a privately operated instance using the URL supplied by its operator.
The Python library supports configurable endpoint URLs and local stdio clients.

For ChatGPT and Codex, see the [plugin package](plugin/getbible/) and
[publishing guide](docs/PLUGIN_PUBLISHING.md). A public submission needs a verified study
endpoint and successful client tests.

The [study guide](docs/STUDY_WORKFLOWS.md) and [examples](site/v2/examples.md) show how to
verify a quotation, find the Greek identifier for a word, check commentary ranges and follow
a public topic to its Scripture references.

## API coverage

| Service | Versions | Capabilities | Upstream contracts |
|---|---|---|---|
| `api` | v2, v3 | Translation, book and chapter data; catalogs; checksums; v2 text indexes | [v2](https://api.getbible.net/v2/openapi.json), [v3](https://api.getbible.net/v3/openapi.json) |
| `query` | v2, v3 | Resolve individual, ranged and grouped scripture references | [v2](https://query.getbible.net/v2/openapi.json), [v3](https://query.getbible.net/v3/openapi.json) |
| `search` | v2, v3 | Full-text search, filters, ranking, pagination and reference lookup; GET and read-only POST | [v2](https://search.getbible.net/v2/openapi.json), [v3](https://search.getbible.net/v3/openapi.json) |
| `dictionaries` | v1 | Catalogs, metadata, word indexes, definitions, Strong's entries and checksums | [v1](https://dictionaries.getbible.net/v1/openapi.json) |
| `commentaries` | v1 | Catalogs, metadata, book/chapter commentary, introductions and checksums | [v1](https://commentaries.getbible.net/v1/openapi.json) |
| `bookmarks` | v1 | Public topics, verse associations, localized names and checksums | [v1](https://bookmarks.getbible.net/v1/openapi.json) |

The full profile publishes all nine upstream OpenAPI documents and supports operation discovery
and execution. Both profiles preserve native verse text, v3 tokens, spans and paragraph markers.

## What the two transports mean

| Transport | Who runs the server? | How a client connects | Best use |
|---|---|---|---|
| Streamable HTTP | GetBible or another service operator | `https://mcp.getbible.net/` or the operator's MCP URL | Remote MCP clients |
| stdio | The developer installs this package locally | Client launches `getbible-mcp --transport stdio` | Desktop tools, private environments, local process control |

stdio does not create a public endpoint. The MCP host starts the command as a child process and
exchanges JSON-RPC messages over standard input and output. That local process still reads scripture
from the public GetBible API.

Streamable HTTP connects to a remote MCP service using the same package and tool contract.
The host chooses its endpoint path, including `/` or a named path such as `/mcp`. Use the supplied
URL exactly; upstream API versions remain tool arguments.

## Public API access and translation rights

Public access requires no account or token by default. Traffic limits, HTTP errors and upstream
availability still apply; an integration must handle them instead of assuming every request succeeds.
Administrators issue tokens for approved access to individual endpoints.

Use the translation catalog for copyright and rich translation metadata; query/search and chapter
results carry compact metadata. Preserve and honor each translation's rights, and each study
module's provenance and license. This repository's GPL license applies to the MCP software and does
not relicense upstream content.

Correct API use is conditioned on honoring the hash-validation cycle described below. An
integration that keeps cached scripture without revalidating its hashes is not complying with the
GetBible API usage agreement.

## MCP capabilities

### Study tools

Both profiles offer these 16 read-only tools. Start a local study server with
`getbible-mcp --transport stdio --profile study`. For Streamable HTTP, see
[client setup and verification](docs/CLIENTS.md#verify-a-remote-endpoint).

| Tool | Purpose |
|---|---|
| `list_translations` | Discover translations, copyright information, metadata, scope, and catalog hashes. |
| `list_books` | Discover numbered and localized book names and hashes. |
| `list_chapters` | Discover chapters and chapter hashes. |
| `query_verses` | Resolve selected/grouped verses, retaining native version-specific data. |
| `search_verses` | Search scripture with the upstream filters and pagination. |
| `list_dictionaries` | Find available dictionaries and lexicons by ID, language and Strong’s prefix. |
| `get_dictionary_metadata` | Check a dictionary’s source, rights and coverage. |
| `search_dictionary_entries` | Find a page of matching IDs by headword, alias or identifier. |
| `get_dictionary_entry` | Read one entry by its exact ID with its links and citations. |
| `list_commentaries` | Find the published commentary modules and their IDs. |
| `get_commentary_metadata` | Check a commentary’s attribution, rights and versification. |
| `get_commentary_books` | Discover which books and chapters a module covers. |
| `get_commentary_passage` | Select comments covering a verse or intersecting an inclusive range in one chapter. |
| `list_topics` | Browse and search public topic summaries and localized names. |
| `get_topic` | Read a page of a topic’s Scripture coordinates. |
| `get_verse_topics` | List public topic IDs associated with a specific verse. |

In the study profile, `list_translations` accepts `query`, `limit` and `offset` and returns ten
editions per page by default. Use `next_offset` for the next page. `search_verses` defaults to
five matches. The full profile preserves the original complete translation catalog and search
defaults. Use the advertised schema for the connected profile.

### Additional tools in the full profile

The default profile also includes these seven tools for a total of 23.

| Tool | Purpose |
|---|---|
| `get_scripture` | Retrieve a complete translation, book, or chapter with a consistency-checked hash. |
| `get_hash` | Read one translation, book, or chapter `.sha` value. |
| `get_hash_manifest` | Read bulk checksum data for scheduled cache sweeps. |
| `check_for_updates` | Compare stored hashes and receive exact invalidation actions. |
| `discover_apis` | Discover services, supported versions and authoritative contracts. |
| `describe_api_operation` | List operations or inspect exact inputs, outputs and documented errors. |
| `call_api_operation` | Execute any operation in the supported contracts, including text, checksums and read-only search POST. |

All tools are read-only, non-destructive, and idempotent. Scripture tools default to
`api_version: "v3"`; use `"v2"` explicitly for v2 data. Generic operation tools require a service and
version, because operation IDs and parameter names differ across contracts. HTTP POST search is a
read operation and does not change server data.

For `check_for_updates`, specify `api_version` in each watched item so one batch can safely check
several versions.

### Resources

- `getbible://docs/cache-policy`
- `getbible://docs/usage-policy`
- `getbible://docs/study-workflows` — study workflows and source attribution

The full profile also publishes `getbible://docs/api`, all nine
`getbible://openapi/{service}/{version}` contracts and the `design_getbible_integration` prompt.

## Mandatory scripture-cache integrity

The MCP server keeps no upstream result cache and recommends using query and search results directly.
A downstream application choosing to cache an eligible response must:

1. Include service, API version and all request inputs in the cache key; retain source HTTP freshness.
2. Never retain data beyond 30 days (2,592,000 seconds); honor shorter HTTP freshness, `Age`, `Expires`,
   `no-cache` and `no-store`. An unchanged hash does not grant an indefinite lifetime.
3. Invalidate the changed scope and every cached descendant.
4. Validate the published checksum where available and fetch replacements into temporary storage.
5. Atomically replace the stale record.

`get_scripture` checks the matching `.sha` value before and after retrieving JSON. If a build changes
mid-request, it retries once instead of returning mismatched data and hash. Scripture `.sha` files
contain SHA-1 values; dictionary, commentary and bookmark manifests use SHA-256. Query results have
no chapter-hash envelope. Search `query.sha` describes the source translation, not the result payload.
Query/search TTL comes from HTTP headers, not a promised JSON field.

See [site/v2/cache-policy.md](site/v2/cache-policy.md).

## Quick local stdio setup

Clone the repository and build an isolated environment:

```bash
git clone https://github.com/getbible/mcp.git getbible-mcp
cd getbible-mcp
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-deps .
```

Configure the MCP client with the absolute executable path:

```json
{
  "mcpServers": {
    "getbible": {
      "command": "/absolute/path/getbible-mcp/.venv/bin/getbible-mcp",
      "args": ["--transport", "stdio"]
    }
  }
}
```

Do not wrap or embed Python inside a shell configuration. The client launches the installed Python
entry point directly.

See [docs/CLIENTS.md](docs/CLIENTS.md) for stdio, remote, and Inspector examples.

Python, JavaScript and PHP applications can connect to the same MCP endpoint using a
compatible client. This project ships one Python server package; npm/Composer server packages are
not required. Ordinary applications can also call the existing REST endpoints directly. The MCP
endpoint uses versioned JSON-RPC discovery and tool requests. The documentation under `site/v2/` describes
MCP package 2.x and covers every supported upstream API version.

## Python library interface

`getbible_mcp.create_app(profile="study")` returns a standalone ASGI application exposing the
study tools. `getbible_mcp.create_runtime(profile="study")` returns the application, MCP server,
client and settings together. Both factories use `GETBIBLE_MCP_PROFILE` when the profile is
omitted and default to `full`. Importing the package does not create a default client or server.

The factory default is `/mcp`; the host can select `/` or another supported exact path. Clients use
the complete endpoint URL published by that host, without appending an API version or assuming a suffix.

The embedding application owns the ASGI lifespan. If mounting the returned application in a parent,
the parent must enter the child's `app.router.lifespan_context(app)` so MCP startup and HTTP client
cleanup run correctly. See [architecture](docs/ARCHITECTURE.md) for package boundaries and
[configuration](docs/OPERATIONS.md) for settings. API infrastructure setup is outside this package.

## Downloadable packages, TestPyPI, and PyPI

Every successful `test` workflow run builds and smoke-tests one wheel and one source distribution.
GitHub keeps them for 30 days in the run's **Artifacts** section under the name
`python-package-distributions`. This includes runs started manually from **Actions → test → Run
workflow**, so a package can be downloaded and tested without publishing anything.

The separate `publish-testpypi` workflow is manually triggered and publishes validated artifacts to
TestPyPI. Production publishing runs only after a pull request is merged into `main`. GitHub must
confirm that the triggering commit is that PR's final merge commit before the workflow validates
and publishes the package and creates its GitHub tag/release. Open pull requests, direct pushes
and manual dispatch cannot publish to production. Retry an incomplete release by rerunning its
original post-merge workflow; matching existing PyPI files are not uploaded again.

TestPyPI uses Trusted Publishing. Production PyPI reads the project or account token only from the
`PYPI_MCP_TOKEN` GitHub Actions secret in the protected `pypi` environment. See
[docs/PUBLISHING.md](docs/PUBLISHING.md) for the download, TestPyPI, secret setup, and production
release procedures.

`sync-openapi` checks all nine upstream contracts daily and on demand. Changed contracts receive a
coordinated patch-version bump and full validation before the workflow creates or updates one pull
request. Review and merge that PR to release the update automatically. Unchanged contracts do
nothing. The generic tools gain newly described API operations and schemas from the contracts;
unsupported semantics fail validation and require a reviewed implementation change. The workflow
does not auto-merge or rewrite curated convenience tools.

## Development

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pip install --no-deps -e .
chmod +x scripts/check
./scripts/check
```

The suite covers all bundled contracts, request validation and serialization, version-preserving
responses, HTTP freshness, hash-consistent reads, MCP schema discovery, both transports, static
documents, CLI behavior and release packaging. Tests use local fixtures and mock HTTP transports.

Run `.venv/bin/python scripts/check_endpoint.py` to check the official full service. Add
`--upstreams` for representative reads across the nine contracts. To check a study service,
specify `--profile study` and its exact `--url`. Use `--expect-version` with the release
intended for that service. The probe limits requests, response sizes and timeouts and runs
only on demand. See [client testing](docs/CLIENTS.md#verify-a-remote-endpoint).

## Repository layout

```text
src/getbible_mcp/       Python MCP implementation
site/                   Guides and all nine exact OpenAPI snapshots
docs/                   Package architecture, clients, configuration and publishing
tests/                  Unit and protocol integration tests
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Client connections](docs/CLIENTS.md)
- [Package configuration and updates](docs/OPERATIONS.md)
- [Security model](SECURITY.md)
- [Testing](docs/TESTING.md)
- [Publishing to PyPI](docs/PUBLISHING.md)
- [MCP Registry publishing](docs/REGISTRY.md)

## Versioning

This package uses the stable official Python MCP SDK 2.3.0 and a host-selected HTTP endpoint.
Package versions and upstream API versions are independent. Scripture tools default to v3; v2
remains fully available through explicit version selection. Never mix upstream v2 and v3 payloads
under one cache key.

The nine packaged contracts and [static snapshots](site/contracts/) are reviewed release inputs.
Use `.venv/bin/python scripts/refresh_contracts.py --check` to check upstream drift, or `--write` to
refresh the packaged and static copies together. Run the full checks before committing an API
contract update. Do not handwrite reduced OpenAPI substitutes. The nine files under `site/contracts/`
are the complete static API catalog.

## License

The GetBible MCP software is licensed under the [GNU General Public License, version 2 or later](LICENSE).
Scripture translations remain governed by the copyright information returned for each translation;
the software license does not relicense scripture content.
