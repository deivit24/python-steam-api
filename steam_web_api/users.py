import json
from typing import Any, Union

from .client import Client
from .constants import API_APP_WISHLIST, MAX_IDS_PER_SUMMARY_REQUEST


class Users:
    """Steam Users API client"""

    def __init__(self, client: Client):
        """Constructor for Steam Users class"""
        self.__client = client

    def __get(self, path: str, **params: Any) -> Any:
        """Calls a Web API endpoint and returns the whole body"""
        return self.__client.request("get", path, params=params)

    def search_user(self, search: str) -> Union[dict, str]:
        """Searches for exact match

        Args:
            search (str): steam user. For example 'the12thchairman'

        Returns:
            The same shape as ``get_user_details``, or Steam's message (str) if nothing matches.
        """
        search_response = self.__get("/ISteamUser/ResolveVanityURL/v1/", vanityurl=search)["response"]

        if search_response["success"] != 1:
            return search_response["message"]
        steam_id = search_response["steamid"]
        return self.get_user_details(steam_id)

    def get_user_details(self, steam_id: str, single=True) -> dict:
        """Gets user/player details by steam ID

        Args:
            steam_id (str): Steam 64 ID
            single (bool, optional): Gets one player. Defaults to True. When false, steam_id can be a string of steamids
            and delimited by a ','

        """
        if single:
            players = self.__get_player_summaries(steam_id).get("players")
            return {"player": players[0] if players else None}

        steam_ids = steam_id.split(",")
        players = []
        for i in range(0, len(steam_ids), MAX_IDS_PER_SUMMARY_REQUEST):
            batch = steam_ids[i : i + MAX_IDS_PER_SUMMARY_REQUEST]
            players.extend(self.__get_player_summaries(",".join(batch))["players"])
        return {"players": players}

    def __get_player_summaries(self, steam_ids: str) -> dict:
        return self.__get("/ISteamUser/GetPlayerSummaries/v2/", steamids=steam_ids)["response"]

    def get_user_friends_list(self, steam_id: str, enriched=True) -> dict:
        """Gets friend list of a user

        Args:
            steam_id (str): Steam 64 ID
            enriched (bool, optional): Enriches the response with user details. Defaults to True.
        """
        friends_list = self.__get("/ISteamUser/GetFriendList/v1/", steamid=steam_id)["friendslist"]
        if enriched:
            return {"friends": self._transform_friends(friends_list)}
        return friends_list

    def get_user_recently_played_games(self, steam_id: str) -> dict:
        """Gets recently played games

        Args:
            steam_id (str): Steam 64 ID
        """
        return self.__get("/IPlayerService/GetRecentlyPlayedGames/v1/", steamid=steam_id)["response"]

    def get_owned_games(self, steam_id: str, include_appinfo=True, includ_free_games=True) -> dict:
        """Gets all owned games of a user by steam id

        Args:
            steam_id (str): Steam 64 ID
            include_appinfo (bool, optional): Includes app/game info. Defaults to True.
            includ_free_games (bool, optional): Includes free games. Defaults to True.
        """
        return self.__get(
            "/IPlayerService/GetOwnedGames/v1/",
            steamid=steam_id,
            include_appinfo=include_appinfo,
            include_played_free_games=includ_free_games,
        )["response"]

    def get_user_steam_level(self, steam_id: str) -> dict:
        """Gets user steam level

        Args:
            steam_id (str): Steam 64 ID
        """
        return self.__get("/IPlayerService/GetSteamLevel/v1/", steamid=steam_id)["response"]

    def get_user_badges(self, steam_id: str) -> dict:
        """Gets user steam badges

        Args:
            steam_id (str): Steam 64 ID
        """
        return self.__get("/IPlayerService/GetBadges/v1/", steamid=steam_id)["response"]

    def get_community_badge_progress(self, steam_id: str, badge_id: int) -> dict:
        """Gets user community badge progress

        Args:
            steam_id (str): Steam 64 ID
            badge_id (int): Badge ID
        """
        path = "/IPlayerService/GetCommunityBadgeProgress/v1"
        return self.__get(path, steamid=steam_id, badgeid=badge_id)["response"]

    def get_account_public_info(self, steam_id: str) -> dict:
        """Gets account public info

        Args:
            steam_id (str): Steam 64 ID
        """
        return self.__get("/IGameServersService/GetAccountPublicInfo/v1", steamid=steam_id)

    def get_player_bans(self, steam_id: str) -> dict:
        """Gets account bans info

        Args:
            steam_id (str): Steam 64 ID
        """
        return self.__get("/ISteamUser/GetPlayerBans/v1", steamids=steam_id)

    def _transform_friends(self, friends_list: dict) -> list[dict]:
        """Merges each friend's relationship info into their player summary"""
        relationships = {friend["steamid"]: friend for friend in friends_list["friends"]}
        friends = self.get_user_details(",".join(relationships), single=False)["players"]
        for friend in friends:
            relationship = relationships[friend["steamid"]]
            friend["relationship"] = relationship["relationship"]
            friend["friend_since"] = relationship["friend_since"]
        return friends

    def get_steamid(self, vanity: str) -> dict:
        """Get steamid64 from vanity URL

        Args:
            vanity (str): Vanity URL
        """
        return self.__get("/ISteamUser/ResolveVanityURL/v1", vanityurl=vanity)["response"]

    def get_profile_wishlist(self, steam_id: str) -> list:
        """Gets a user's wishlist. Does not need an API key.

        Args:
            steam_id (str): Steam 64 ID

        Returns:
            The wishlist items, or an empty list if there are none to show.
        """
        response = self.__client.get(API_APP_WISHLIST, params={"steamid": steam_id})
        body = json.loads(response.text)
        # A failed lookup is reported as {"success": 2} instead of an error status.
        if body.get("success"):
            return []
        return body["response"].get("items", [])

    def get_shared_games(self, steam_id: str, token: str, include_owned: bool = False) -> dict:
        """Gets shared games from family library. This is an undocumented API endpoint.

        Args:
            steam_id (str): Steam 64 ID
            token (str): Steam access token, which can be fetched from
                https://store.steampowered.com/pointssummary/ajaxgetasyncconfig
        """
        # include_own must be 1 to get all shared games. Despite its name, it does not mean games the user owns.
        response = self.__get(
            "/IFamilyGroupsService/GetSharedLibraryApps/v1",
            steamids=steam_id,
            access_token=token,
            family_groupid=0,
            include_own=1,
            include_non_games=0,
            include_excluded=0,
            include_free=0,
        )["response"]
        # Family-excluded games (MMO/MP games, delisted games) usually slip past include_excluded and
        # include_free but still cannot be shared, so filter on exclude_reason.
        response["apps"] = [
            game
            for game in response["apps"]
            if game["exclude_reason"] == 0 and (include_owned or steam_id not in game["owner_steamids"])
        ]
        return response
