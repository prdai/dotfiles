import pytest

from open_access_papers import europepmc, fulltext, openalex


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ({"world": [1], "hello": [0]}, "hello world"),
        ({"b": [2, 0], "a": [1]}, "b a b"),
        (None, None),
        ({}, None),
    ],
)
def test_reconstruct_abstract(raw, expected):
    assert openalex.reconstruct_abstract(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10.1038/nature14539", "https://doi.org/10.1038/nature14539"),
        ("doi:10.1038/nature14539", "https://doi.org/10.1038/nature14539"),
        ("https://doi.org/10.1038/nature14539", "https://doi.org/10.1038/nature14539"),
        ("W2741809807", "https://openalex.org/W2741809807"),
        ("w2741809807", "https://openalex.org/W2741809807"),
        ("https://openalex.org/W2741809807", "https://openalex.org/W2741809807"),
    ],
)
def test_normalize_identifier(raw, expected):
    assert openalex.normalize_identifier(raw) == expected


@pytest.mark.parametrize("raw", ["", "arxiv:1234.5678", "not-an-id"])
def test_normalize_identifier_rejects_unknown(raw):
    with pytest.raises(ValueError, match="identifier|unsupported"):
        openalex.normalize_identifier(raw)


def test_xml_to_text_strips_markup_and_whitespace():
    xml = "<article><title>Deep learning</title><body><p>Neural  networks</p></body></article>"
    assert europepmc.xml_to_text(xml) == "Deep learning Neural networks"


def test_html_to_text_skips_scripts_and_styles():
    html = "<html><head><style>body{}</style><script>alert(1)</script></head><body><p>Hello <b>world</b></p></body></html>"
    assert fulltext.html_to_text(html) == "Hello world"


def test_pdf_text_empty_bytes_raises():
    with pytest.raises(Exception):
        fulltext.pdf_text(b"not a pdf")


def test_fetch_full_text_validates_max_chars():
    with pytest.raises(ValueError, match="max_chars"):
        fulltext.fetch_full_text("10.1038/nature14539", max_chars=0)
