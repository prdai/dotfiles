import os
import time

import httpx

USER_AGENT = "open-access-papers-mcp/0.1 (+https://github.com/prdai/dotfiles)"
TIMEOUT_SECONDS = 30.0
MAX_ATTEMPTS = 3
RETRY_STATUSES = {429, 500, 502, 503, 504}

_client: httpx.Client | None = None


def client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(
            timeout=TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
    return _client


def get(url: str, params: dict[str, str] | None = None) -> httpx.Response:
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client().get(url, params=params)
        except httpx.HTTPError as error:
            last_error = error
        else:
            if response.status_code not in RETRY_STATUSES:
                if response.is_error:
                    raise httpx.HTTPStatusError(
                        f"GET {response.url} returned {response.status_code}",
                        request=response.request,
                        response=response,
                    )
                return response
            last_error = httpx.HTTPStatusError(
                f"GET {response.url} returned {response.status_code}",
                request=response.request,
                response=response,
            )
        if attempt + 1 < MAX_ATTEMPTS:
            time.sleep(2**attempt)
    raise RuntimeError(f"GET {url} failed after {MAX_ATTEMPTS} attempts") from last_error


def polite_params(extra: dict[str, str]) -> dict[str, str]:
    email = os.environ.get("OPEN_ACCESS_EMAIL", "").strip()
    if email:
        extra["mailto"] = email
    return extra
