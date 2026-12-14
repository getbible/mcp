# Get Bible plugin package

The Get Bible plugin **1.2.0** uses the public GetBible APIs through MCP. Study workflows
target **getbible-mcp 2.2.0**. See [GetBible](https://getBible.net),
[MCP documentation](https://getBible.net/mcp) and the
[publishing guide](../../docs/PLUGIN_PUBLISHING.md).

## Connection

The development configuration points to the general service at
[https://mcp.getbible.net/](https://mcp.getbible.net/). Use the exact root URL with
Streamable HTTP and anonymous access. Check its advertised tools before testing.
An older hosted build can lack dedicated study operations.

Use a verified study-profile deployment for the public package. That instance offers
16 read-only tools. It excludes the general API executor. A Python package release
does not change the hosted service or publish a directory listing.

## Package contents

- `plugin.json` contains the portable manifest, presentation, five positive cases,
  three negative cases and release notes.
- `mcp.json` declares the anonymous remote connection.
- `skills/bible-study/` includes instructions for exact Scripture quotations, links to
  [the reader](https://app.getbible.life/), attributed commentary, dictionary lookups
  and public topic research. The plugin has no access to private notes or bookmarks.
- `assets/` holds the original project images and `LICENSE` covers the software.
- `.codex-plugin/plugin.json` and `.mcp.json` support older local hosts.
- `submission.json` tracks publisher work. `test-cases.json` is a supplemental
  regression plan. The repository package is for development and review preparation.

## Test the connection

Use the [endpoint checker](../../docs/PLUGIN_PUBLISHING.md) against the selected service.
In ChatGPT, enable the candidate in a fresh conversation and run the eight cases in
`plugin.json`. Check the real quotations, sources and reader links. Record the observed
results separately from the expected behavior.

For a local Codex plugin test, copy this complete directory to `plugins/getbible` in a trusted
test repository. Add this entry to that repository's `.agents/plugins/marketplace.json`:

```json
{
  "name": "getbible-local",
  "interface": {"displayName": "GetBible local test"},
  "plugins": [{
    "name": "getbible",
    "source": {"source": "local", "path": "./plugins/getbible"},
    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
    "category": "Education & Research"
  }]
}
```

Keep any existing marketplace entries. The source path is relative to the test repository root.
Restart the desktop client, select that local marketplace and install Get Bible. Enable its MCP
server and test in a new conversation. The marketplace authentication policy is an installation
setting. This public MCP connection itself has no credentials. This local test does not publish
to the public directory. The [official packaging guide](https://developers.openai.com/plugins/build/plugins)
defines the format and supported host behavior.

## Branding

The listing uses the 512 × 512 project logo and the composer uses the 210 × 210 GetBible
website icon. The Python wheel embeds its existing 230 × 230 icon for MCP discovery.
These images identify GetBible. They do not authorize unrelated services to represent
themselves as GetBible.
