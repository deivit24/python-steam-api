"""Pure helpers for building request URLs and headers."""

from typing import Any, Optional
from urllib.parse import urlencode


def clean_params(params: Optional[dict] = None) -> dict:
    """Drops ``None`` values and converts lists and booleans to Steam's string format"""
    cleaned: dict[str, Any] = {}
    for name, value in (params or {}).items():
        if value is None:
            continue
        if isinstance(value, list):
            value = ",".join(value)
        elif isinstance(value, bool):
            value = "true" if value else "false"
        cleaned[name] = value
    return cleaned


def build_url(url: str, key: str, params: Optional[dict] = None) -> str:
    """Builds a Web API URL, with the API key as the first query parameter"""
    query = urlencode(clean_params(params))
    keyed_url = url + "?key=" + key
    return f"{keyed_url}&{query}" if query else keyed_url
