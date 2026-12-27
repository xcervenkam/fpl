"""Read-only access to selected public FPL endpoints."""

import json
import re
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
    return fetch_path(ENDPOINTS[endpoint], timeout=timeout, attempts=attempts)


def fetch_path(
    path: str, *, timeout: float = 20, attempts: int = 3, before_attempt=None,
    stop_on_rate_limit: bool = False,
) -> tuple[bytes, str]:
    """Fetch an internal API path; an optional callback throttles every attempt."""
    if attempts < 1:
        raise ValueError("attempts must be positive")
    if not (path in ENDPOINTS.values() or re.fullmatch(
        r"(?:element-summary/[1-9]\d*/|event/[1-9]\d*/live/)", path
    )):
        raise ValueError("Unsupported API path")
    request = Request(
        BASE_URL + path,
        headers={"User-Agent": "FPL-Analytics-Lab/0.1 (read-only research)"},
    )
    for attempt in range(attempts):
        try:
            if before_attempt is not None:
                before_attempt()
            with urlopen(request, timeout=timeout) as response:
                body = response.read()
            json.loads(body)  # Reject HTML error pages and malformed JSON.
            return body, datetime.now(UTC).isoformat()
        except HTTPError as exc:
            if (exc.code == 429 and stop_on_rate_limit) or (
                exc.code not in (429, 500, 502, 503, 504) or attempt == attempts - 1
            ):
                raise
        except (URLError, TimeoutError):
            if attempt == attempts - 1:
                raise
        if attempt < attempts - 1:
            time.sleep(2**attempt)
    raise RuntimeError("Unreachable retry state")
