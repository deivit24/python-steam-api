"""Pure functions that turn Steam store HTML into Python data."""

from typing import Optional

from bs4 import BeautifulSoup, SoupStrainer, Tag

_DISCOUNT_CLASS = "game_purchase_discount_countdown"


def parse_search_results(html: str) -> list[dict]:
    """Parses the store's search suggestions into a list of apps

    Links without an app ID (bundles, packages) are skipped.
    """
    soup = BeautifulSoup(html, features="html.parser")
    return [_parse_match(link) for link in soup.find_all("a", attrs={"data-ds-appid": True})]


def parse_discount(html: str) -> Optional[str]:
    """Returns the discount countdown text of a store page, or ``None`` if there is none"""
    # Store pages are large; only build the elements we need.
    soup = BeautifulSoup(html, features="html.parser", parse_only=SoupStrainer(class_=_is_discount_class))
    countdown = soup.find(class_=_DISCOUNT_CLASS)
    return None if countdown is None else countdown.text


def _is_discount_class(value: Optional[str]) -> bool:
    # While parsing, the strainer may see the whole class attribute rather than one class.
    return value is not None and _DISCOUNT_CLASS in value.split()


def _parse_match(link: Tag) -> dict:
    app = {
        "id": [int(app_id) for app_id in link["data-ds-appid"].split(",")],
        "link": link["href"],
    }
    for div in link.find_all("div"):
        classes = div.get("class") or [""]
        if classes[0] == "match_name":
            app["name"] = div.text
        elif classes[0] == "match_price":
            app["price"] = div.text
        elif classes[0] == "match_img":
            image = div.find("img")
            if image and image.has_attr("src"):
                app["img"] = image["src"]
    return app
