from collections.abc import Iterator
from html.parser import HTMLParser
from io import BytesIO
from typing import Any

from pypdf import PdfReader

from . import europepmc
from .http import get
from .openalex import get_work

MAX_CHARS = 20_000
MAX_ALLOWED_CHARS = 200_000
MIN_HTML_TEXT_CHARS = 200


class _TextExtractor(HTMLParser):
    SKIP_TAGS = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip_depth:
            text = data.strip()
            if text:
                self.parts.append(text)


def fetch_full_text(identifier: str, max_chars: int = MAX_CHARS) -> dict[str, Any]:
    if not 1 <= max_chars <= MAX_ALLOWED_CHARS:
        raise ValueError(f"max_chars must be between 1 and {MAX_ALLOWED_CHARS}")
    work = get_work(identifier)
    errors: list[str] = []
    for source, url, text in fetch_texts(work, errors):
        if not text:
            errors.append(f"{source}: no extractable text at {url}")
            continue
        total_chars = len(text)
        return {
            **metadata(work),
            "source": source,
            "url": url,
            "text": text[:max_chars],
            "truncated": total_chars > max_chars,
            "returned_chars": min(total_chars, max_chars),
            "total_chars": total_chars,
        }
    detail = "; ".join(errors) if errors else "work has no open-access location"
    raise ValueError(f"no open-access full text found for {identifier}: {detail}")


def fetch_texts(work: dict[str, Any], errors: list[str]) -> Iterator[tuple[str, str, str]]:
    doi = work.get("doi")
    if doi:
        try:
            pmc = europepmc.full_text(doi)
        except Exception as error:
            errors.append(f"europepmc: {error}")
            pmc = None
        if pmc:
            yield pmc["source"], pmc["url"], pmc["text"]

    seen: set[str] = set()
    for key, source in (
        ("pdf_url", "pdf"),
        ("oa_url", "open_access"),
        ("landing_page_url", "landing_page"),
    ):
        url = work.get(key)
        if not url or url in seen:
            continue
        seen.add(url)
        try:
            yield source, url, read_text(url)
        except Exception as error:
            errors.append(f"{source}: {error}")


def read_text(url: str) -> str:
    if not url.startswith(("https://", "http://")):
        raise ValueError(f"unsupported URL scheme: {url}")
    response = get(url)
    content_type = response.headers.get("content-type", "").lower()
    if "pdf" in content_type or response.content.startswith(b"%PDF"):
        return pdf_text(response.content)
    text = html_to_text(response.text)
    if len(text) < MIN_HTML_TEXT_CHARS:
        return ""
    return text


def pdf_text(payload: bytes) -> str:
    reader = PdfReader(BytesIO(payload))
    pages = [page.extract_text() or "" for page in reader.pages]
    return normalize_whitespace("\n".join(pages))


def html_to_text(payload: str) -> str:
    parser = _TextExtractor()
    parser.feed(payload)
    return normalize_whitespace(" ".join(parser.parts))


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def metadata(work: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": work.get("id"),
        "doi": work.get("doi"),
        "title": work.get("title"),
        "authors": work.get("authors"),
        "year": work.get("year"),
    }
