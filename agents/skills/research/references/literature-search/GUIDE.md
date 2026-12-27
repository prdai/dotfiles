---
name: literature-search
description: Search academic literature using Semantic Scholar, arXiv, and OpenAlex APIs. Returns structured JSONL with title, authors, year, venue, abstract, citations, and BibTeX. Use when the user needs to find papers, check related work, or build a bibliography.
argument-hint: [search-query]
---

# Literature Search

Search multiple academic databases to find relevant papers.

## Input

- `$ARGUMENTS` — The search query (natural language)

## MCP Tools (preferred when available)

Inspect active MCP tool catalogs first; fall back to the Python scripts below when matching MCP tools are unavailable or when bulk JSONL files are needed.

- **Multi-source discovery**: concurrent cross-database search (Semantic Scholar, OpenAlex, CrossRef, PubMed, Google Scholar, dblp, etc.), DOI/open-access resolution, PDF download, and text extraction.
- **Preprint search, LaTeX, and BibTeX**: fielded preprint search, abstracts, section-level Markdown/LaTeX reads (instead of manual source tarballs), citation graphs, and BibTeX export.
- **Researcher identity & author works (ORCID)**: disambiguate authors by name, affiliation, DOI, PMID, ROR/external ID, or grant number; inspect profiles, affiliations, funding, and work lists; chain returned DOIs/PMIDs/arXiv IDs into multi-source search or reading tools. ORCID is an identity registry without citation counts or full text, and empty sections may be private or unpopulated.
- **Paywalled PDF fallback**: when open-access sources cannot retrieve a needed PDF and a fallback PDF-retrieval MCP tool is available, look up by DOI (preferred) or title/keyword and download the PDF.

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
2. Run Semantic Scholar / multi-source search (via available literature MCP tools or `search_semantic_scholar.py`) with expanded queries; for author-targeted searches, disambiguate the researcher via available researcher-identity MCP tools first and chain their works' DOIs/PMIDs/arXiv IDs into literature or reading tools
3. Run arXiv search (via available preprint MCP tools or `search_arxiv.py`) for very recent preprints (< 3 months)
4. Optionally run OpenAlex / CrossRef (via available literature MCP tools or the Python scripts) for broader coverage, and use a paywalled PDF-retrieval MCP tool only as fallback if full text of a hit is unavailable via open access
5. Merge and deduplicate results
6. Rank by: citations (0.3) + recency (0.3) + venue quality (0.2) + relevance (0.2)
7. Present structured results table (use an available MCP BibTeX export tool or `bibtex_manager.py` for BibTeX)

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
