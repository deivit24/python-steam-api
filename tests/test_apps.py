import pytest

from steam_web_api import Steam, SteamAPIError

STORE = "https://store.steampowered.com"


def match(app_ids: str, name: str) -> str:
    first_id = app_ids.split(",")[0]
    return (
        f'<a data-ds-appid="{app_ids}" href="{STORE}/app/{first_id}/X/?snr=1">'
        f'<div class="match_name">{name}</div><div class="match_img"><img src="https://img/{first_id}.jpg"></div>'
        '<div class="match_price">$9.99</div></a>'
    )


def test_search_parses_results(server, steam):
    server.reply("search/suggest", match("1", "Café &amp; Pizza \U0001f355") + '<a data-ds-bundleid="9">b</a>')

    assert steam.apps.search_games("cafe") == {
        "apps": [
            {
                "id": [1],
                "link": f"{STORE}/app/1/X/?snr=1",
                "name": "Café & Pizza \U0001f355",
                "img": "https://img/1.jpg",
                "price": "$9.99",
            }
        ]
    }


def test_search_encodes_the_term(server, steam):
    server.reply("search/suggest", "")

    steam.apps.search_games("Tom & Jerry #1")

    assert server.urls == [f"{STORE}/search/suggest?term=Tom+%26+Jerry+%231&f=games&cc=US&realm=1&l=english"]


def test_search_fetches_discounts_in_result_order(server, steam):
    server.reply("search/suggest", match("1", "One") + match("2,3", "Two"))
    server.reply("/app/1/", '<p class="game_purchase_discount_countdown big">Ends soon</p>')
    server.reply("/app/2/", "<div></div>")

    apps = steam.apps.search_games("x", fetch_discounts=True)["apps"]

    assert [(app["id"], app["has_discount"], app["discount"]) for app in apps] == [
        ([1], True, "Ends soon"),
        ([2, 3], False, None),
    ]


@pytest.mark.parametrize("failing", ["search/suggest", "/app/1/"])
def test_search_raises_on_store_errors(server, steam, failing):
    server.reply("search/suggest", match("1", "One"))
    server.reply("/app/1/", "")
    server.reply(failing, "boom", status=500)

    with pytest.raises(SteamAPIError, match="500 Reason"):
        steam.apps.search_games("x", fetch_discounts=True)


def test_app_details_works_without_a_key(server):
    server.reply("appdetails", {"5": {"success": True}})

    assert Steam(None).apps.get_app_details(5) == {"5": {"success": True}}
    assert server.urls == [f"{STORE}/api/appdetails?appids=5&cc=US&filters=basic"]


def test_file_details_skips_unset_parameters(server, steam):
    server.reply("GetDetails", {"response": {}})

    steam.apps.file_service_get_details("OTHER", [11, 12])

    assert "publishedfileids%5B1%5D=12" in server.urls[0]
    assert "appid=" not in server.urls[0]


@pytest.mark.parametrize(("options", "expected"), [({}, 30.0), ({"timeout": 5}, 5)])
def test_every_request_has_a_timeout(server, options, expected):
    server.reply("search/suggest", match("1", "One"))
    server.reply("/app/1/", "")
    server.reply("GetBadges", {"response": {}})

    with Steam("KEY", **options) as steam:
        steam.apps.search_games("x", fetch_discounts=True)
        steam.users.get_user_badges("1")

    assert server.timeouts == [expected] * 3
