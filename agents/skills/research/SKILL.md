---
name: research
description: "Use for academic and open-source research workflows: 6-phase systematic literature surveys, multi-source paper search (Semantic Scholar, arXiv, OpenAlex, CrossRef), multi-perspective literature reviews, GitHub repository discovery and code analysis, novelty assessment, 3-persona paper self-review, and reviewer-driven paper revision. Trigger when asked to research a topic, survey papers, search literature, analyze research repos, check idea novelty, review a paper draft, or revise a paper from peer review. Routes on demand to the matching playbook under references/."
---

# Research

One entry point for academic literature, open-source repository research, novelty checks, and paper review workflows. Read the matching guide before running scripts or writing outputs, then load only the references that guide points to.

## Route

| Task | Read |
|---|---|
| 6-phase systematic literature survey (frontier, survey, deep dive, code, synthesis, report) | `references/deep-research/GUIDE.md` |
| Search academic databases (Semantic Scholar, arXiv, OpenAlex, CrossRef) and generate BibTeX | `references/literature-search/GUIDE.md` |
| Multi-perspective literature review using expert-persona Q&A dialogue | `references/literature-review/GUIDE.md` |
| 6-phase GitHub repository discovery, code deep dive, and integration blueprint | `references/github-research/GUIDE.md` |
| Harsh-critic novelty assessment with multi-round literature checks | `references/novelty-assessment/GUIDE.md` |
| 3-persona academic paper self-review (NeurIPS form) with reflection refinement | `references/self-review/GUIDE.md` |
| Map reviewer comments to sections, apply targeted revisions, and verify improvements | `references/paper-revision/GUIDE.md` |

## MCP servers

Three local research MCP servers are configured in OpenCode and T3 Code (`enabled: false` by default; toggle on for research sessions). Use them first when active, and fall back to the bundled Python scripts when disabled or when a workflow requires bulk JSONL output for `paper_db.py`. See `references/mcp-tools.md` for tool names and playbook mappings.

| Server | Role | Key tools |
|---|---|---|
| `paper-search` | Multi-source search, DOI lookup, open-access download and text read | `search_papers`, `search_semantic`, `search_openalex`, `search_crossref`, `get_crossref_paper_by_doi`, `download_with_fallback`, `read_*_paper` |
| `arxiv` | arXiv search, bounded Markdown/LaTeX section reads, citation graph, BibTeX, watches | `search_papers`, `get_abstract`, `download_paper`, `get_paper_outline`, `read_paper_section`, `get_paper_latex_section`, `citation_graph`, `export_citations` |
| `scihub` | Fallback lookup and PDF download for paywalled DOIs/titles unavailable via open access | `search_scihub_by_doi`, `search_scihub_by_title`, `search_scihub_by_keyword`, `download_scihub_pdf` |

## Shared rules

- Load guides and inner references on demand. Read only the guide needed for the active task.
- Prefer open-access MCP tools (`paper-search`, `arxiv`) before `scihub` fallback; fall back to the bundled Python scripts when MCP servers are disabled.
- Replace `<skill-dir>` in script commands with the installed `research` skill directory (for example `~/.agents/skills/research`).
- Scripts use Python 3 stdlib unless a guide names optional packages (`pymupdf` / `pymupdf4llm` / `pypdf` for PDF extraction, authenticated `gh` CLI for GitHub API queries).
- For higher Semantic Scholar rate limits, export `SEMANTIC_SCHOLAR_API_KEY` instead of reading keys from hardcoded paths.
- Prioritize peer-reviewed venues over preprints and mark non-peer-reviewed papers with `(preprint)` in citations.
- Never fabricate citations, metrics, or experiment outputs. State gaps and unverified claims directly.

## Reference layout

Each playbook keeps its own `references/` and `scripts/` directories under `references/<name>/` with its entry file named `GUIDE.md`, so skill scanners register only this top-level skill. Shared MCP server mappings live at `references/mcp-tools.md`. `literature-search`, `literature-review`, `novelty-assessment`, and `github-research` also invoke shared search and database scripts under `references/deep-research/scripts/`.

## Attribution

Adapted from [lingzhi227/agent-research-skills](https://github.com/lingzhi227/agent-research-skills) (commit `9e6c085`). See [../ATTRIBUTION.md](../ATTRIBUTION.md).
