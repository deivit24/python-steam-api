"""Exceptions raised by the library."""

from typing import Optional


class SteamAPIError(Exception):
    """An error response from Steam.

    Subclasses ``Exception``, so existing ``except Exception`` handlers keep working.

    Attributes:
        status_code: HTTP status code of the response.
    """

    def __init__(self, message: Optional[str], status_code: int):
        super().__init__(message)
        self.status_code = status_code
