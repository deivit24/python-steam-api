"""HTTP layer: every request the library makes goes through this module."""

import json
from http.cookiejar import DefaultCookiePolicy
from typing import Any, Optional, Union

import requests

from .constants import API_BASE_URL, DEFAULT_TIMEOUT
from .exceptions import SteamAPIError
from .utils import build_url, clean_params


class Client:
    """Steam API HTTP client"""

    def __init__(self, key: str = "", headers: Optional[dict] = None, timeout: Optional[float] = DEFAULT_TIMEOUT):
        """Constructor for Steam API HTTP client

        Args:
            key (str): Steam Web API key
            headers (dict, optional): Extra headers sent with Web API requests
            timeout (float, optional): Seconds to wait for Steam before giving up. ``None`` waits forever.
        """
        self.key = key
        self.__headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            **clean_params(headers),
        }
        self.__timeout = timeout
        # One session so connections are reused between calls. Cookies are not kept
        # between calls, so each request stays independent of the ones before it.
        self.__session = requests.Session()
        self.__session.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))

    def request(
        self,
        method: str,
        url: str,
        data: Optional[dict] = None,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> Any:
        """Sends an authenticated Web API request and returns the decoded body

        Args:
            method (str): HTTP method
            url (str): Path relative to the Web API base URL
            data (dict, optional): JSON body
            params (dict, optional): Query parameters
            headers (dict, optional): Extra headers for this request

        Raises:
            SteamAPIError: Steam answered with an error
        """
        response = self.__session.request(
            method,
            build_url(API_BASE_URL + url, self.key, params),
            data=json.dumps(data) if data else "",
            headers={**self.__headers, **clean_params(headers)},
            timeout=self.__timeout,
        )
        return self.__parse(response)

    def get(self, url: str, params: Optional[dict] = None) -> requests.Response:
        """Sends a GET request without the API key, for public endpoints

        Args:
            url (str): Full URL
            params (dict, optional): Query parameters
        """
        return self.__session.get(url, params=params, timeout=self.__timeout)

    def close(self) -> None:
        """Releases pooled connections"""
        self.__session.close()

    @staticmethod
    def __parse(response: requests.Response) -> Union[dict, list, str]:
        try:
            body = json.loads(response.text)
        except ValueError:
            body = {}

        if isinstance(body, dict) and body.get("code") is not None:
            raise SteamAPIError(body.get("description"), response.status_code)
        if response.status_code >= 400:
            message = f"{response.status_code} {response.reason} {response.text}"
            raise SteamAPIError(message, response.status_code)
        if not response.text:
            return "OK"
        return body
