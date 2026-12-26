---
name: literature-search
description: Search academic literature using Semantic Scholar, arXiv, and OpenAlex APIs. Returns structured JSONL with title, authors, year, venue, abstract, citations, and BibTeX. Use when the user needs to find papers, check related work, or build a bibliography.
argument-hint: [search-query]
---

# Literature Search

Search multiple academic databases to find relevant papers.

## Input

- `$ARGUMENTS` — The search query (natural language)

## MCP Tools (preferred when enabled)

See [../mcp-tools.md](../mcp-tools.md) for full tool lists and harness toggles. Fall back to the Python scripts below when MCP servers are disabled or when bulk JSONL files are needed.

- **Multi-source discovery (`paper-search`)**: `search_papers` for concurrent deduplicated search, or targeted `search_semantic`, `search_openalex`, `search_crossref`, `search_google_scholar`, `search_pubmed`, `search_dblp`; `get_crossref_paper_by_doi` and `search_unpaywall` for DOI resolution and open-access links; `download_with_fallback` and `read_*_paper` for full text.
- **arXiv search, LaTeX, and BibTeX (`arxiv`)**: `search_papers` (field syntax `ti:/au:/abs:/cat:`), `get_abstract`, `list_paper_latex_sections` / `get_paper_latex_section` (replaces manual source tarballs), `citation_graph`, and `export_citations`.
- **Paywalled PDF fallback (`scihub`)**: when open-access sources cannot retrieve a needed PDF, resolve via `search_scihub_by_doi` (preferred) or `search_scihub_by_title` / `search_scihub_by_keyword`, then fetch with `download_scihub_pdf`.

## Scripts

### Semantic Scholar (primary — best for ML/AI, has BibTeX)
```bash
python <skill-dir>/references/deep-research/scripts/search_semantic_scholar.py \
  --query "QUERY" --max-results 20 --year-range 2022-2026 \
  --api-key "${SEMANTIC_SCHOLAR_API_KEY:-}" \
  -o results_s2.jsonl
```

Key flags: `--peer-reviewed-only`, `--top-conferences`, `--min-citations N`, `--venue NeurIPS ICML`

### arXiv (latest preprints)
```bash
python <skill-dir>/references/deep-research/scripts/search_arxiv.py \
  --query "QUERY" --max-results 10 -o results_arxiv.jsonl
```

### OpenAlex (broadest coverage, free, no API key)
```bash
python <skill-dir>/references/literature-search/scripts/search_openalex.py \
  --query "QUERY" --max-results 20 --year-range 2022-2026 \
  --min-citations 5 -o results_openalex.jsonl
```

### Merge & Deduplicate
```bash
python <skill-dir>/references/deep-research/scripts/paper_db.py merge \
  --inputs results_s2.jsonl results_arxiv.jsonl results_openalex.jsonl \
  --output merged.jsonl
```

### CrossRef (DOI-based lookup, broadest type coverage)
```bash
python <skill-dir>/references/literature-search/scripts/search_crossref.py \
  --query "QUERY" --rows 10 --output results_crossref.jsonl
```

Key flags: `--bibtex` (output .bib format), `--rows N`

### Download arXiv Source (get .tex files)
```bash
python <skill-dir>/references/literature-search/scripts/download_arxiv_source.py \
  --title "Paper Title" --output-dir arxiv_papers/
```

Key flags: `--arxiv-id 1706.03762`, `--metadata`, `--max-results N`

### Generate BibTeX from results
```bash
python <skill-dir>/references/deep-research/scripts/bibtex_manager.py \
  --jsonl merged.jsonl --output references.bib
```

## Workflow

1. Expand the user's query into 2-4 complementary search queries
2. Run Semantic Scholar / multi-source search (`paper-search` `search_papers` or `search_semantic`, or `search_semantic_scholar.py`) with expanded queries
3. Run arXiv (`arxiv` `search_papers` or `search_arxiv.py`) for very recent preprints (< 3 months)
4. Optionally run OpenAlex / CrossRef (`paper-search` `search_openalex` / `search_crossref`, or the Python scripts) for broader coverage, and use `scihub` only as fallback if full text of a paywalled hit is needed
5. Merge and deduplicate results
6. Rank by: citations (0.3) + recency (0.3) + venue quality (0.2) + relevance (0.2)
7. Present structured results table (use `arxiv` `export_citations` or `bibtex_manager.py` for BibTeX)

## Venue Quality Tiers

**Tier 1:** NeurIPS, ICML, ICLR, ACL, EMNLP, NAACL, CVPR, ICCV, ECCV, KDD, AAAI, IJCAI, SIGIR, WWW
**Tier 2:** AISTATS, UAI, COLT, COLING, EACL, WACV, JMLR, TACL
**Tier 3:** Workshops, arXiv preprints — mark with `(preprint)`

## Output Format

Present results as a table + detailed entries with BibTeX keys. Always note preprint status.

## Related Guides
- Downstream: [literature-review](../literature-review/GUIDE.md)
- See also: [deep-research](../deep-research/GUIDE.md), [novelty-assessment](../novelty-assessment/GUIDE.md)

## Source
Adapted from [lingzhi227/agent-research-skills (`skills/literature-search/SKILL.md`)](https://github.com/lingzhi227/agent-research-skills/blob/main/skills/literature-search/SKILL.md).
