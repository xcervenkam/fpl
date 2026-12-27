"""Read-only access to the two public FPL endpoints used by the first data increment."""

import json
import time
from datetime import UTC, datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://fantasy.premierleague.com/api/"
ENDPOINTS = {"bootstrap": "bootstrap-static/", "fixtures": "fixtures/"}


def fetch_json(endpoint: str, *, timeout: float = 20, attempts: int = 3) -> tuple[bytes, str]:
    """Fetch JSON bytes with bounded retries; return bytes and UTC completion time."""
    if endpoint not in ENDPOINTS:
        raise ValueError(f"Unsupported endpoint: {endpoint}")
    if attempts < 1:
        raise ValueError("attempts must be positive")
    request = Request(
        BASE_URL + ENDPOINTS[endpoint],
        headers={"User-Agent": "FPL-Analytics-Lab/0.1 (read-only research)"},
    )
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read()
            json.loads(body)  # Reject HTML error pages and malformed JSON.
            return body, datetime.now(UTC).isoformat()
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == attempts - 1:
                raise
        except (URLError, TimeoutError):
            if attempt == attempts - 1:
                raise
        if attempt < attempts - 1:
            time.sleep(2**attempt)
    raise RuntimeError("Unreachable retry state")
