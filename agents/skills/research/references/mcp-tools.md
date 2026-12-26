# Research MCP servers

Optional local MCP servers configured in OpenCode (`opencode/opencode.json`) and T3 Code (`t3code/userdata/settings.json`). All three stay `enabled: false` by default so non-research sessions do not carry their tool schemas. Enable the ones needed for a research session, then fall back to the bundled Python scripts whenever an MCP server is disabled or unavailable.

## Retrieval order

1. **Discovery and open-access retrieval first**: use `paper-search` for multi-source academic search (`Semantic Scholar`, `OpenAlex`, `CrossRef`, `PubMed`, `Google Scholar`, `Unpaywall`, `dblp`, etc.) and `arxiv` for arXiv search, bounded reading, LaTeX sections, citation graphs, and BibTeX.
2. **Paywalled full-text fallback**: when an open-access PDF is unavailable through `paper-search` or `arxiv` and the full text is needed, use `scihub` (resolve by DOI first, then title, then download). Only use `scihub` when the user explicitly allows or requests fallback retrieval; check local policy and copyright rules.
3. **Script fallback and JSONL pipelines**: when MCP servers are disabled, or when a workflow needs bulk JSONL output for `paper_db.py` / `bibtex_manager.py`, run the Python scripts under `references/deep-research/scripts/` and `references/literature-search/scripts/` (or append MCP findings via `paper_db.py add`).

## Server reference

### `paper-search` (`uvx --with mcp<2 paper-search-mcp`)

Multi-source discovery, DOI resolution, open-access PDF download, and direct PDF text extraction across 20+ academic indices.

| Task | Tools |
|---|---|
| Unified multi-source search with dedupe | `search_papers` |
| Platform-specific search | `search_semantic`, `search_openalex`, `search_crossref`, `search_arxiv`, `search_google_scholar`, `search_pubmed`, `search_pmc`, `search_biorxiv`, `search_medrxiv`, `search_dblp`, `search_europepmc`, `search_core`, `search_doaj`, `search_base`, `search_zenodo`, `search_hal`, `search_ssrn`, `search_iacr`, `search_openaire`, `search_citeseerx` |
| DOI lookup and open-access check | `get_crossref_paper_by_doi`, `search_unpaywall` |
| Download with open-access fallback chain | `download_with_fallback` (`use_scihub=false` by default), `download_<source>` |
| Extract text from downloaded PDFs | `read_<source>_paper` (for example `read_semantic_paper`, `read_openalex_paper`, `read_crossref_paper`, `read_arxiv_paper`) |

### `arxiv` (`uvx arxiv-mcp-server`)

Focused arXiv search, local caching (`~/.arxiv-mcp-server/papers`), section-level Markdown and LaTeX reading, citation traversal, BibTeX export, and topic alerts.

| Task | Tools |
|---|---|
| Search and metadata | `search_papers` (supports `ti:`, `au:`, `abs:`, `cat:`, `AND`/`OR`/`ANDNOT`, date filters), `get_abstract` |
| Bounded reading loop | `download_paper` -> `get_paper_outline` -> `read_paper_section` (also `read_paper`, `search_paper_text`, `list_papers`) |
| Author-submitted LaTeX | `list_paper_latex_sections`, `get_paper_latex_section`, `get_paper_latex` |
| Citation graph and BibTeX | `citation_graph` (references and citing papers via Semantic Scholar), `export_citations` |
| Standing topic alerts | `watch_topic`, `list_watches`, `check_alerts`, `unwatch_topic` |

### `scihub` (`uvx scihub-mcp`)

Multi-mirror Sci-Hub lookup with CrossRef metadata enrichment (`w8s/scihub-mcp`). Use as a fallback when a required paper is behind a paywall and not available from open-access sources.

| Task | Tools |
|---|---|
| Lookup by DOI (preferred) | `search_scihub_by_doi` |
| Lookup by title (resolves DOI via CrossRef) | `search_scihub_by_title` |
| Keyword discovery with mirror availability check | `search_scihub_by_keyword` |
| Save PDF to disk | `download_scihub_pdf` (takes `pdf_url` from a lookup result and local `output_path`) |

## Workflow mapping

| Playbook | Primary MCP usage |
|---|---|
| `deep-research` | Phases 1-2: `paper-search` (`search_papers`, `search_semantic`, `search_openalex`) + `arxiv` (`search_papers`, `citation_graph`, `check_alerts`). Phase 3: `arxiv` (`download_paper`, `get_paper_outline`, `read_paper_section`, `get_paper_latex_section`), `paper-search` (`download_with_fallback`, `read_*_paper`), `scihub` fallback for paywalled full text. Phase 6: `arxiv` `export_citations`. |
| `literature-search` | `paper-search` (`search_papers`, `search_semantic`, `search_openalex`, `search_crossref`, `get_crossref_paper_by_doi`, `search_unpaywall`) + `arxiv` (`search_papers`, `get_paper_latex_section`, `export_citations`) + `scihub` for paywalled PDFs. |
| `literature-review` | Per-persona Q&A search via `paper-search` and `arxiv` (`search_papers`, `get_abstract`, `read_paper_section`, `citation_graph`), plus `scihub` when checking paywalled details. |
| `novelty-assessment` | Multi-round overlap checks across `paper-search` (`search_papers`, `search_semantic`, `search_google_scholar`, `search_openalex`) and `arxiv` (`search_papers`, `citation_graph`), plus `scihub` to inspect paywalled methods rather than judging from abstracts alone. |
| `github-research` | Paper-to-repo lookup via `arxiv` (`get_abstract`, `search_paper_text`, `get_paper_latex_section`) and `paper-search` (`search_papers`, `get_crossref_paper_by_doi`), plus `scihub` when repo links only appear inside a paywalled PDF. |
| `self-review` | Verify related-work claims, baselines, and citations with `paper-search` (`search_papers`, `get_crossref_paper_by_doi`), `arxiv` (`search_papers`, `get_abstract`), and `scihub` for paywalled baselines. |
| `paper-revision` | Find and verify missing citations requested by reviewers with `paper-search` (`search_papers`, `get_crossref_paper_by_doi`), `arxiv` (`search_papers`, `export_citations`), and `scihub` when checking a cited paywalled paper before adding it. |
