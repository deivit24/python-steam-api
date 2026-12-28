from typing import Optional

from .apps import Apps
from .client import Client
from .constants import DEFAULT_TIMEOUT
from .users import Users


class Steam:
    """Steam API client"""

    def __init__(self, key: str = "", headers: Optional[dict] = None, timeout: Optional[float] = DEFAULT_TIMEOUT):
        """Constructor for Steam API client

        Args:
            key (str): Steam Web API key
            headers (dict, optional): Extra headers sent with Web API requests
            timeout (float, optional): Seconds to wait for Steam before giving up. ``None`` waits forever.
        """
        self.__client = Client(key, headers=headers, timeout=timeout)
        self.__users = Users(self.__client)
        self.__apps = Apps(self.__client)

    def __enter__(self) -> "Steam":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        """Releases pooled connections"""
        self.__client.close()

    @property
    def users(self) -> Users:
        return self.__users

    @property
    def apps(self) -> Apps:
        return self.__apps
