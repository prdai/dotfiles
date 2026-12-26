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

Optional research MCP servers (`paper-search`, `arxiv`, `scihub`) may be available in the active session. Inspect their exposed tools at runtime rather than assuming fixed tool names, and fall back to the bundled Python scripts when an MCP server is unavailable or when a workflow needs bulk JSONL output for `paper_db.py`.

| Server | Role |
|---|---|
| `paper-search` | Multi-source academic discovery, DOI/open-access lookup, PDF download, and text extraction |
| `arxiv` | arXiv search, abstracts, local caching, bounded Markdown/LaTeX section reads, citation graphs, BibTeX export, and topic watches |
| `scihub` | Fallback lookup and PDF download for paywalled papers unavailable through open-access sources |

## Shared rules

- Load guides and inner references on demand. Read only the guide needed for the active task.
- Prefer open-access MCP servers (`paper-search`, `arxiv`) before `scihub` fallback; fall back to the bundled Python scripts when MCP servers are unavailable.
- Replace `<skill-dir>` in script commands with the installed `research` skill directory (for example `~/.agents/skills/research`).
- Scripts use Python 3 stdlib unless a guide names optional packages (`pymupdf` / `pymupdf4llm` / `pypdf` for PDF extraction, authenticated `gh` CLI for GitHub API queries).
- For higher Semantic Scholar rate limits, export `SEMANTIC_SCHOLAR_API_KEY` instead of reading keys from hardcoded paths.
- Prioritize peer-reviewed venues over preprints and mark non-peer-reviewed papers with `(preprint)` in citations.
- Never fabricate citations, metrics, or experiment outputs. State gaps and unverified claims directly.

## Reference layout

Each playbook keeps its own `references/` and `scripts/` directories under `references/<name>/` with its entry file named `GUIDE.md`, so skill scanners register only this top-level skill. `literature-search`, `literature-review`, `novelty-assessment`, and `github-research` also invoke shared search and database scripts under `references/deep-research/scripts/`.

## Attribution

Adapted from [lingzhi227/agent-research-skills](https://github.com/lingzhi227/agent-research-skills) (commit `9e6c085`). See [../ATTRIBUTION.md](../ATTRIBUTION.md).
