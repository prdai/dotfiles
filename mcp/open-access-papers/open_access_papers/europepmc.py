from typing import Any
from xml.etree import ElementTree

from .http import get, polite_params

BASE_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest"


def find_record(doi: str) -> dict[str, Any] | None:
    doi = doi.removeprefix("https://doi.org/").removeprefix("http://doi.org/").strip()
    if not doi:
        return None
    params = polite_params(
        {"query": f'DOI:"{doi}"', "format": "json", "resultType": "core", "pageSize": "1"}
    )
    payload = get(f"{BASE_URL}/search", params).json()
    results = payload.get("resultList", {}).get("result", [])
    return results[0] if results else None


def full_text(doi: str) -> dict[str, Any] | None:
    record = find_record(doi)
    if not record:
        return None
    pmcid = record.get("pmcid")
    if not pmcid:
        return None
    identifier = pmcid if pmcid.startswith("PMC") else f"PMC{pmcid}"
    response = get(
        f"{BASE_URL}/{identifier}/fullTextXML",
        polite_params({}),
    )
    text = xml_to_text(response.text)
    if not text:
        return None
    return {
        "source": "europepmc",
        "url": f"https://europepmc.org/article/PMC/{identifier.removeprefix('PMC')}",
        "text": text,
    }


def xml_to_text(payload: str) -> str:
    root = ElementTree.fromstring(payload)
    chunks = (" ".join(chunk.split()) for chunk in root.itertext())
    return " ".join(chunk for chunk in chunks if chunk)
