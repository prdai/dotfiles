import logging
from typing import Any

from mcp.server.mcpserver import MCPServer

from . import fulltext, openalex

mcp = MCPServer(
    "open-access-papers",
    instructions=(
        "Find and read open-access scholarly papers. Sources are OpenAlex for "
        "metadata and open-access locations and Europe PMC for open-access full text."
    ),
)


@mcp.tool()
def search_papers(
    query: str, limit: int = openalex.DEFAULT_LIMIT, open_access_only: bool = False
) -> list[dict[str, Any]]:
    """Search scholarly works by title, abstract, author, or keyword. Returns open-access URLs when available."""
    return openalex.search_works(query, limit=limit, open_access_only=open_access_only)


@mcp.tool()
def get_paper(identifier: str) -> dict[str, Any]:
    """Get metadata, abstract, and open-access links for a DOI, OpenAlex work ID, or URL."""
    return openalex.get_work(identifier)


@mcp.tool()
def get_full_text(identifier: str, max_chars: int = fulltext.MAX_CHARS) -> dict[str, Any]:
    """Read open-access full text for a DOI, OpenAlex work ID, or URL. Tries Europe PMC XML, then the paper's open-access PDF or HTML."""
    return fulltext.fetch_full_text(identifier, max_chars=max_chars)


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    mcp.run()


if __name__ == "__main__":
    main()
