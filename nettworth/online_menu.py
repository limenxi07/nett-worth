"""Finds the menu on a place's own website.

It starts at the website Google lists, and follows links that look like the usual menu. It stays
on that website, except to open a page or file on another site that a link calls a menu. If a menu
page has no prices in its words, its pictures are used. It opens a few pages at most, and obeys
robots.txt. If a site refuses, it is left alone: nothing here tries to get around a block.
"""

import re
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser

MOST_PAGES = 12  # opened on one website
MOST_PICTURES = 30  # opened on one website
SMALLEST_PICTURE = 100_000  # bytes. Logos and icons are smaller than a picture of a menu
MOST_BYTES = 20_000_000
MOST_CHARACTERS = 60_000
SECONDS = 20
AGENT = "Mozilla/5.0 (compatible; menu-reader)"

MENU_WORDS = re.compile(r"menu|carte|food|drink|beverage|lunch|dinner|brunch", re.I)
UNUSUAL = re.compile(  # menus that are not what a customer normally orders from, and articles
    r"christmas|xmas|festive|new.?year|valentine|cater|event|private|party|gift|blog|/post", re.I
)
LANDING = re.compile(r"/home/?$", re.I)  # some sites open on a page that only says "Enter"
PICTURES = {"image/jpeg": "jpg", "image/png": "png"}
SOCIAL = ("facebook.com", "instagram.com", "tiktok.com", "linktr.ee")  # these need an account
FEWEST_PRICES = 3  # a page with fewer cannot hold a menu with 3 prices
PRICE = re.compile(r"\$\s?\d|\b\d+\.\d{1,2}\b")


@dataclass(frozen=True)
class Fetched:
    url: str  # after any redirect
    content_type: str
    body: bytes
    updated: str | None = None  # the date it last changed, if the website says


@dataclass(frozen=True)
class MenuPage:
    url: str
    kind: str  # "pdf", "txt", "jpg" or "png"
    content: bytes
    updated: str | None


# Opens a web address. Returns None if it is missing, refused or not allowed by robots.txt.
Fetch = Callable[[str], Fetched | None]


def find_menu_pages(website: str, fetch: Fetch, is_menu: bool = False) -> list[MenuPage]:
    """The menu pages, PDFs and pictures on this website, in the order they are linked.

    `is_menu` means the address is the menu itself, not the website's first page.
    """
    if not website.startswith("http") or _host(website).endswith(SOCIAL):
        return []
    pages: list[MenuPage] = []
    waiting = [(website, is_menu)]  # (address, whether its link looked like a menu)
    seen = {_same_page(website)}
    opened = 0
    pictures_left = MOST_PICTURES
    while waiting and opened < MOST_PAGES:
        url, looks_like_menu = waiting.pop(0)
        opened += 1
        fetched = fetch(url)
        if not fetched or _host(fetched.url) != _host(url):
            continue
        if "pdf" in fetched.content_type:
            pages.append(MenuPage(fetched.url, "pdf", fetched.body, fetched.updated))
            continue
        if looks_like_menu and (kind := _picture_kind(fetched)):
            pages.append(MenuPage(fetched.url, kind, fetched.body, fetched.updated))
            continue
        if "html" not in fetched.content_type:
            continue
        reader = _PageReader()
        reader.feed(fetched.body.decode("utf-8", errors="ignore"))
        text = "\n".join(reader.text)[:MOST_CHARACTERS]
        if looks_like_menu and len(re.findall(r"\d+", text)) >= FEWEST_PRICES:
            pages.append(MenuPage(fetched.url, "txt", text.encode(), fetched.updated))
        if looks_like_menu and len(PRICE.findall(text)) < FEWEST_PRICES:
            pictures = dict.fromkeys(_full_size(urljoin(fetched.url, p)) for p in reader.pictures)
            chosen = list(pictures)[:pictures_left]
            pictures_left -= len(chosen)
            pages += _open_pictures(chosen, fetch)
        if is_menu and url == website and len(PRICE.findall(text)) >= FEWEST_PRICES:
            break  # this is the menu. Its links may lead to another outlet's
        if _host(url) != _host(website):
            continue  # a menu on another site: go no further there
        for target, words in reader.links:
            try:
                link = urldefrag(urljoin(fetched.url, target)).url
                _host(link)
            except ValueError:  # an address that is not one, such as "http://[menu]"
                continue
            is_menu_link = _looks_like_menu(link, words)
            on_this_site = _host(link) == _host(website)
            if (
                (is_menu_link or LANDING.search(link))
                and (on_this_site or _menu_elsewhere(link, words))
                and _same_page(link) not in seen
            ):
                seen.add(_same_page(link))
                waiting.append((link, is_menu_link))
    return pages


def _open_pictures(addresses: Iterable[str], fetch: Fetch) -> list[MenuPage]:
    """The pictures big enough to be a menu. Some will be food: the AI finds no prices in those."""
    found = []
    for address in addresses:
        if _host(address).endswith(SOCIAL):
            continue  # a tracker, not a picture
        fetched = fetch(address)
        if fetched and (kind := _picture_kind(fetched)):
            found.append(MenuPage(fetched.url, kind, fetched.body, fetched.updated))
    return found


def _picture_kind(fetched: Fetched) -> str | None:
    """ "jpg" or "png", or None if this is not a picture or is too small to be a menu."""
    if len(fetched.body) < SMALLEST_PICTURE:
        return None
    return PICTURES.get(fetched.content_type.partition(";")[0])


def _full_size(picture: str) -> str:
    """Wix, which many restaurants use, puts the original's address before "/v1/"."""
    return picture.split("/v1/")[0] if _host(picture) == "static.wixstatic.com" else picture


def fetch_page(url: str) -> Fetched | None:
    """Open a real web address, if the site's robots.txt allows it."""
    if not url.startswith(("https://", "http://")):
        return None  # never a file on this computer
    try:
        if not _allowed(url):
            return None
        return _open(url)
    except (URLError, HTTPException, OSError, ValueError):
        return None  # missing, refused, too slow, too big or a broken address


def _allowed(url: str) -> bool:
    address = urlparse(url)
    robots = RobotFileParser()
    try:
        page = _open(f"{address.scheme}://{address.netloc}/robots.txt")
    except HTTPError as error:
        # The robots.txt standard, RFC 9309: a 4xx answer means the site has no rules for robots,
        # and a 5xx one means stay away. 429 is "too many requests", so that means stay away too.
        # If the page itself then refuses, it is not opened either.
        return error.code < 500 and error.code != 429
    robots.parse(page.body.decode("utf-8", errors="ignore").splitlines())
    return robots.can_fetch(AGENT, url)


class _StayOnSite(urllib.request.HTTPRedirectHandler):
    """Refuses to be sent to another site, whose robots.txt has not been checked."""

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> Any:
        if _host(newurl) != _host(req.full_url):
            return None  # the redirect is then an error
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(_StayOnSite)


def _open(url: str) -> Fetched:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with OPENER.open(request, timeout=SECONDS) as answer:
        kind = answer.headers.get("Content-Type", "")
        updated = _date(answer.headers.get("Last-Modified"))
        body = answer.read(MOST_BYTES + 1)
        if len(body) > MOST_BYTES:
            raise ValueError("Too big: part of a PDF cannot be read")
        return Fetched(answer.geturl(), kind.lower(), body, updated)


def _date(header: str | None) -> str | None:
    try:
        return parsedate_to_datetime(header).date().isoformat() if header else None
    except ValueError:
        return None


def _looks_like_menu(link: str, words: str) -> bool:
    described = f"{urlparse(link).path} {words}"
    return bool(MENU_WORDS.search(described)) and not UNUSUAL.search(described)


def _menu_elsewhere(link: str, words: str) -> bool:
    """Whether a link to another site calls itself a menu. Its address alone is not enough:
    "/food-review" is usually an article."""
    return (
        link.startswith("http")
        and "menu" in words.lower()
        and not _host(link).endswith(SOCIAL)
    )


def _host(url: str) -> str:
    return urlparse(url).netloc.lower().removeprefix("www.")


def _same_page(url: str) -> tuple[str, str, str]:
    address = urlparse(url)
    return _host(url), address.path.rstrip("/"), address.query


class _PageReader(HTMLParser):
    """Collects the words and pictures on a page, and each link with the words inside it."""

    HIDDEN = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.pictures: list[str] = []
        self._hidden = 0
        self._in_link = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.HIDDEN:
            self._hidden += 1
        elif tag == "a" and (target := dict(attrs).get("href")):
            self.links.append((target, ""))
            self._in_link = True
        elif tag == "img" and (source := dict(attrs).get("src")):
            self.pictures.append(source)

    def handle_endtag(self, tag: str) -> None:
        if tag in self.HIDDEN:
            self._hidden = max(0, self._hidden - 1)
        elif tag == "a":
            self._in_link = False

    def handle_data(self, data: str) -> None:
        words = " ".join(data.split())
        if self._hidden or not words:
            return
        self.text.append(words)
        if self._in_link:
            target, before = self.links[-1]
            self.links[-1] = (target, f"{before} {words}".strip())
