import os
from typing import Any

import httpx

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
_client: httpx.Client | None = None


def set_client(client: httpx.Client | None) -> None:
    global _client
    _client = client


def request(method: str, path: str, **kwargs: Any) -> httpx.Response:
    if _client is not None:
        return _client.request(method, path, **kwargs)

    with httpx.Client(base_url=API_BASE_URL, timeout=5.0) as client:
        return client.request(method, path, **kwargs)
