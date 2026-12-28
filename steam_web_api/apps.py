import json
from concurrent.futures import ThreadPoolExecutor
from typing import Optional
from urllib.parse import urlencode

from .client import Client
from .constants import API_APP_DETAILS_URL, API_APP_SEARCH_URL, MAX_DISCOUNT_WORKERS
from .exceptions import SteamAPIError
from .parsers import parse_discount, parse_search_results
from .utils import clean_params


class Apps:
    """Steam Apps API client"""

    def __init__(self, client: Client):
        """Constructor for Steam Apps class"""
        self.__client = client

    def get_app_details(self, app_id: int, country="US", filters: Optional[str] = "basic") -> dict:
        """Obtains an apps details

        Args:
            app_id (int): App ID. For example 546560 (Half-Life-Alyx)
            country (str): ISO Country Code
            filters (str): list of keys to return, e.g. "name,platforms,price_overview". If you use multiple appids,
            you must set this parameter to "price_overview".
                The filter basic returns the following keys:
                    type
                    name
                    steam_appid
                    required_age
                    dlc
                    detailed_description
                    about_the_game
                    supported_languages
                    detailed_description
                    supported_languages
                    header_image
                    website
                    pc_requirements
                    mac_requirements
                    linux_requirements
                Any key names except those listed under basic are acceptable as filter values.
                Optional filters:
                    controller_support,
                    fullgame,
                    legal_notice,
                    developers,
                    demos,
                    price_overview,
                    metacritic,
                    categories,
                    genres,
                    screenshots,
                    movies,
                    recommendations,
                    achievements,
        """
        response = self.__client.get(
            API_APP_DETAILS_URL,
            params={"appids": app_id, "cc": country, "filters": filters},
        )
        return json.loads(response.text)

    def get_user_stats(self, steam_id: int, app_id: int) -> dict:
        """Obtains a user's stats for a specific app, includes only completed achievements
        along with app specific information

        Args:
            steam_id (int): Steam 64 ID
            app_id (int): App ID
        """
        return self.__client.request(
            "get",
            "/ISteamUserStats/GetUserStatsForGame/v2/",
            params={"steamid": steam_id, "appid": app_id},
        )

    def get_user_achievements(self, steam_id: int, app_id: int, language: str = "en") -> dict:
        """Obtains information of the user's achievements in the app

        Args:
            steam_id (int): Steam 64 ID
            app_id (int): App ID
            language: (str) Abbreviated language
        """
        return self.__client.request(
            "get",
            "/ISteamUserStats/GetPlayerAchievements/v1/",
            params={"steamid": steam_id, "appid": app_id, "l": language},
        )

    def file_service_get_details(
        self,
        key: str,
        publishedfileids: list[int],
        includetags: bool = True,
        includeadditionalpreviews: bool = True,
        includechildren: bool = True,
        includekvtags: bool = True,
        includevotes: bool = True,
        short_description: bool = True,
        includeforsaledata: bool = True,
        includemetadata: bool = True,
        language: Optional[int] = None,
        return_playtime_stats: int = 30,
        appid: Optional[int] = None,
        strip_description_bbcode: bool = True,
        desired_revision: Optional[int] = None,
        includereactions: bool = False,
        admin_query: bool = True,
    ) -> dict:
        """Queries files with the Steamworks Web API

        Args:
            key (str): Steamworks Web API user authentication key.
            publishedfileids (List[int]): Set of published file IDs to retrieve details for.
            includetags (bool): If true, return tag information in the returned details.
            includeadditionalpreviews (bool): If true, return preview information in the returned details.
            includechildren (bool): If true, return children in the returned details.
            includekvtags (bool): If true, return key value tags in the returned details.
            includevotes (bool): If true, return vote data in the returned details.
            short_description (bool): If true, return a short description instead of the full description.
            includeforsaledata (bool): If true, return pricing data, if applicable.
            includemetadata (bool): If true, populate the metadata field.
            language (Optional[int]): Specifies the localized text to return. Defaults to English.
            return_playtime_stats (int): Return playtime stats for the specified number of days before today.
            appid (Optional[int]): App ID associated with the published files.
            strip_description_bbcode (bool): Strips BBCode from descriptions.
            desired_revision (Optional[int]): Return the data for the specified revision.
            includereactions (bool): If true, reactions to items will be returned.
            admin_query (bool): If true, return hidden items.
        """
        params = {
            "key": key,
            "includetags": includetags,
            "includeadditionalpreviews": includeadditionalpreviews,
            "includechildren": includechildren,
            "includekvtags": includekvtags,
            "includevotes": includevotes,
            "short_description": short_description,
            "includeforsaledata": includeforsaledata,
            "includemetadata": includemetadata,
            "language": language,
            "return_playtime_stats": return_playtime_stats,
            "appid": appid,
            "strip_description_bbcode": strip_description_bbcode,
            "desired_revision": desired_revision,
            "includereactions": includereactions,
            "admin_query": admin_query,
        }

        # Add published file IDs to parameters
        for index, file_id in enumerate(publishedfileids):
            params[f"publishedfileids[{index}]"] = file_id

        return self.__client.request("get", "/IPublishedFileService/GetDetails/v1/", params=params)

    def search_games(self, term: str, country: str = "US", fetch_discounts: bool = False) -> dict:
        """Searches for games using the information given

        Args:
            term (str): Search term
            country (str): ISO Country Code
            fetch_discounts (bool): If true, add ``has_discount`` and ``discount`` to each result.
                This loads the store page of every result.
        """
        apps = parse_search_results(self.__get_store_page(self.search_url(term, country)))
        if fetch_discounts:
            self.__add_discounts(apps)
        return {"apps": apps}

    def search_url(self, search: str, country: str = "US") -> str:
        """Builds the store search URL for a term

        Args:
            search (str): Search term
            country (str): ISO Country Code
        """
        params = {"term": search, "f": "games", "cc": country, "realm": 1, "l": "english"}
        return f"{API_APP_SEARCH_URL}?{urlencode(clean_params(params))}"

    def __add_discounts(self, apps: list[dict]) -> None:
        if not apps:
            return
        with ThreadPoolExecutor(max_workers=min(len(apps), MAX_DISCOUNT_WORKERS)) as executor:
            pages = executor.map(self.__get_store_page, [app["link"] for app in apps])
            for app, page in zip(apps, pages):
                discount = parse_discount(page)
                app["has_discount"] = discount is not None
                app["discount"] = discount

    def __get_store_page(self, url: str) -> str:
        response = self.__client.get(url)
        if response.status_code >= 400:
            raise SteamAPIError(f"{response.status_code} {response.reason}", response.status_code)
        return response.text
