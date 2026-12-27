---
name: research
description: "Use for academic and open-source research workflows: 6-phase systematic literature surveys, multi-source paper search (Semantic Scholar, arXiv, OpenAlex, CrossRef), researcher identity and dossier lookup (ORCID), multi-perspective literature reviews, GitHub repository discovery and code analysis, novelty assessment, 3-persona paper self-review, and reviewer-driven paper revision. Trigger when asked to research a topic, survey papers, search literature, disambiguate authors or inspect researcher profiles/affiliations/works, analyze research repos, check idea novelty, review a paper draft, or revise a paper from peer review. Routes on demand to the matching playbook under references/."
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

## MCP tools

If the active session exposes academic research MCP tools (multi-source literature search, preprint/LaTeX section reading, citation graphs, BibTeX export, researcher-identity/ORCID lookup, or full-text PDF retrieval), inspect their live tool schemas and use them first. Prefer open-access search and reading tools before any paywalled fallback retrieval. Use researcher-identity MCP tools to disambiguate authors to persistent ORCID iDs and retrieve profiles, affiliations, works, funding, peer-review records, and provenance, then chain returned DOIs, PMIDs, or arXiv IDs into literature and full-text tools. Fall back to the bundled Python scripts when matching MCP tools are unavailable or when a workflow needs bulk JSONL output for `paper_db.py`.

## Shared rules

- Load guides and inner references on demand. Read only the guide needed for the active task.
- Prefer available open-access literature, preprint, and researcher-identity MCP tools over paywalled fallback retrieval; fall back to the bundled Python scripts when MCP tools are unavailable.
- Treat ORCID as an identity registry, not a complete bibliography or citation index: it carries no citation counts or full text, empty sections may reflect privacy settings or unpopulated entries rather than confirmed absence, and merged records should carry forward the returned primary ORCID iD.
- Replace `<skill-dir>` in script commands with the installed `research` skill directory (for example `~/.agents/skills/research`).
- Scripts use Python 3 stdlib unless a guide names optional packages (`pymupdf` / `pymupdf4llm` / `pypdf` for PDF extraction, authenticated `gh` CLI for GitHub API queries).
- For higher Semantic Scholar rate limits, export `SEMANTIC_SCHOLAR_API_KEY` instead of reading keys from hardcoded paths.
- Prioritize peer-reviewed venues over preprints and mark non-peer-reviewed papers with `(preprint)` in citations.
- Never fabricate citations, metrics, or experiment outputs. State gaps and unverified claims directly.

## Reference layout

Each playbook keeps its own `references/` and `scripts/` directories under `references/<name>/` with its entry file named `GUIDE.md`, so skill scanners register only this top-level skill. `literature-search`, `literature-review`, `novelty-assessment`, and `github-research` also invoke shared search and database scripts under `references/deep-research/scripts/`.

## Attribution

Adapted from [lingzhi227/agent-research-skills](https://github.com/lingzhi227/agent-research-skills) (commit `9e6c085`). See [../ATTRIBUTION.md](../ATTRIBUTION.md).
