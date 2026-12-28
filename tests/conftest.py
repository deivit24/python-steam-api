"""Fake HTTP layer: tests never touch the network or need an API key."""

import json
from typing import Any

import pytest
import requests

from steam_web_api import Steam


class FakeSteam:
    """Stands in for Steam's servers by intercepting every ``requests`` call."""

    def __init__(self) -> None:
        self.routes: dict[str, tuple[int, str]] = {}
        self.urls: list[str] = []
        self.timeouts: list[Any] = []

    def reply(self, url_part: str, body: Any, status: int = 200) -> None:
        self.routes[url_part] = (status, body if isinstance(body, str) else json.dumps(body))

    def handle(self, session: requests.Session, method: str, url: str, **kwargs: Any) -> requests.Response:
        full_url = requests.Request(method.upper(), url, params=kwargs.get("params")).prepare().url
        self.urls.append(full_url)
        self.timeouts.append(kwargs.get("timeout"))
        status, text = next(reply for part, reply in self.routes.items() if part in full_url)
        response = requests.Response()
        response.status_code, response.reason, response.encoding = status, "Reason", "utf-8"
        response._content = text.encode()
        return response


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> FakeSteam:
    fake = FakeSteam()
    monkeypatch.setattr(requests.Session, "request", lambda *args, **kwargs: fake.handle(*args, **kwargs))
    return fake


@pytest.fixture
def steam() -> Steam:
    return Steam("KEY")
