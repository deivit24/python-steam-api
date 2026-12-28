import pytest

from steam_web_api import SteamAPIError

API = "https://api.steampowered.com"


def test_get_user_details(server, steam):
    server.reply("GetPlayerSummaries", {"response": {"players": [{"steamid": "1"}]}})

    assert steam.users.get_user_details("1") == {"player": {"steamid": "1"}}
    assert server.urls == [f"{API}/ISteamUser/GetPlayerSummaries/v2/?key=KEY&steamids=1"]


def test_get_user_details_unknown_id(server, steam):
    server.reply("GetPlayerSummaries", {"response": {"players": []}})

    assert steam.users.get_user_details("1") == {"player": None}


def test_get_user_details_batches_ids(server, steam):
    server.reply("GetPlayerSummaries", {"response": {"players": [{"steamid": "1"}]}})

    result = steam.users.get_user_details(",".join(map(str, range(250))), single=False)

    assert len(server.urls) == 3
    assert len(result["players"]) == 3


def test_search_user_without_match_returns_message(server, steam):
    server.reply("ResolveVanityURL", {"response": {"success": 42, "message": "No match"}})

    assert steam.users.search_user("nobody") == "No match"


def test_friends_are_enriched_with_relationship(server, steam):
    friends = [{"steamid": "2", "relationship": "friend", "friend_since": 5}]
    server.reply("GetFriendList", {"friendslist": {"friends": friends}})
    server.reply("GetPlayerSummaries", {"response": {"players": [{"steamid": "2", "personaname": "Bo"}]}})

    result = steam.users.get_user_friends_list("1")

    assert result == {"friends": [{"steamid": "2", "personaname": "Bo", "relationship": "friend", "friend_since": 5}]}


def test_owned_games_sends_booleans_as_text(server, steam):
    server.reply("GetOwnedGames", {"response": {}})

    steam.users.get_owned_games("1", include_appinfo=False)

    assert server.urls[0].endswith("?key=KEY&steamid=1&include_appinfo=false&include_played_free_games=true")


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"response": {"items": [{"appid": 1}]}}, [{"appid": 1}]),
        ({"response": {}}, []),
        ({"success": 2}, []),
    ],
)
def test_wishlist(server, steam, body, expected):
    server.reply("GetWishlist", body)

    assert steam.users.get_profile_wishlist("1") == expected


@pytest.mark.parametrize(("include_owned", "expected"), [(False, ["other"]), (True, ["mine", "other"])])
def test_shared_games_filtering(server, steam, include_owned, expected):
    apps = [
        {"name": "mine", "owner_steamids": ["1"], "exclude_reason": 0},
        {"name": "other", "owner_steamids": ["2"], "exclude_reason": 0},
        {"name": "excluded", "owner_steamids": ["2"], "exclude_reason": 3},
    ]
    server.reply("GetSharedLibraryApps", {"response": {"apps": apps}})

    result = steam.users.get_shared_games("1", "TOKEN", include_owned=include_owned)

    assert [app["name"] for app in result["apps"]] == expected


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [
        (403, "Forbidden", "403 Reason Forbidden"),
        (200, {"code": 1, "description": "nope"}, "nope"),
    ],
)
def test_error_responses_raise(server, steam, status, body, message):
    server.reply("GetBadges", body, status)

    with pytest.raises(SteamAPIError, match=message) as error:
        steam.users.get_user_badges("1")

    assert error.value.status_code == status


def test_empty_body_returns_ok(server, steam):
    server.reply("GetPlayerBans", "")

    assert steam.users.get_player_bans("1") == "OK"
