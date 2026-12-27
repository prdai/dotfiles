# mcp

Local MCP servers run through `uv` and referenced from `opencode/opencode.json` and `t3code/userdata/settings.json`.

| server | purpose |
|---|---|
| `open-access-papers/` | search scholarly works via OpenAlex, resolve metadata and open-access links, and read open-access full text via Europe PMC or the work's open-access PDF/HTML |

## open-access-papers

Tools:

- `search_papers(query, limit, open_access_only)`: OpenAlex work search with abstracts, citations, and open-access links.
- `get_paper(identifier)`: metadata, abstract, and open-access locations for a DOI, OpenAlex work ID, or URL.
- `get_full_text(identifier, max_chars)`: extracts open-access full text, trying Europe PMC XML first, then the work's open-access PDF or HTML.

Both harness configs keep it `enabled: false` by default. Run it directly from this repo:

```bash
uv run --directory mcp/open-access-papers open-access-papers-mcp
```

Run tests:

```bash
uv run --directory mcp/open-access-papers pytest -q
```

Set `OPEN_ACCESS_EMAIL` to add your email to OpenAlex and Europe PMC polite-pool requests.
