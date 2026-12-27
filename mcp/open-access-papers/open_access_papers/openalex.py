from typing import Any

from .http import get, polite_params

BASE_URL = "https://api.openalex.org"
DEFAULT_LIMIT = 10
MAX_LIMIT = 50


def normalize_identifier(identifier: str) -> str:
    value = identifier.strip()
    if not value:
        raise ValueError("identifier must not be empty; pass a DOI, OpenAlex ID, or URL")
    if value.startswith("https://openalex.org/"):
        return value
    if value.upper().startswith("W") and value[1:].isdigit():
        return f"https://openalex.org/{value.upper()}"
    if value.startswith("https://doi.org/") or value.startswith("http://doi.org/"):
        return value
    if value.startswith("doi:"):
        value = value[4:]
    if value.startswith("10."):
        return f"https://doi.org/{value}"
    raise ValueError(
        f"unsupported identifier {identifier!r}; pass a DOI, OpenAlex work ID (W...), or URL"
    )


def search_works(
    query: str, limit: int = DEFAULT_LIMIT, open_access_only: bool = False
) -> list[dict[str, Any]]:
    if not query.strip():
        raise ValueError("query must not be empty")
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_LIMIT}")
    params = polite_params({"search": query.strip(), "per-page": str(limit)})
    if open_access_only:
        params["filter"] = "is_oa:true"
    payload = get(f"{BASE_URL}/works", params).json()
    return [format_work(work) for work in payload.get("results", [])]


def get_work(identifier: str) -> dict[str, Any]:
    params = polite_params({})
    response = get(f"{BASE_URL}/works/{normalize_identifier(identifier)}", params)
    return format_work(response.json())


def format_work(work: dict[str, Any]) -> dict[str, Any]:
    open_access = work.get("open_access") or {}
    best_location = work.get("best_oa_location") or {}
    primary_location = work.get("primary_location") or {}
    source = (
        best_location.get("source")
        or primary_location.get("source")
        or {}
    )
    authors = [
        authorship["author"]["display_name"]
        for authorship in work.get("authorships", [])
        if authorship.get("author", {}).get("display_name")
    ]
    doi = work.get("doi")
    return {
        "id": work.get("id"),
        "doi": doi,
        "title": work.get("title") or work.get("display_name"),
        "authors": authors,
        "year": work.get("publication_year"),
        "venue": source.get("display_name"),
        "cited_by_count": work.get("cited_by_count"),
        "is_open_access": bool(open_access.get("is_oa")),
        "oa_status": open_access.get("oa_status"),
        "oa_url": open_access.get("oa_url") or best_location.get("pdf_url"),
        "pdf_url": best_location.get("pdf_url"),
        "landing_page_url": best_location.get("landing_page_url"),
        "license": best_location.get("license"),
        "abstract": reconstruct_abstract(work.get("abstract_inverted_index")),
    }


def reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str | None:
    if not inverted_index:
        return None
    positions: list[tuple[int, str]] = []
    for word, indexes in inverted_index.items():
        positions.extend((index, word) for index in indexes)
    if not positions:
        return None
    positions.sort()
    return " ".join(word for _, word in positions)
