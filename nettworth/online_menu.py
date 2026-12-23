"""Finds the menu on a place's own website, for places with no readable menu photo.

It starts at the website Google lists, and follows links that look like the usual menu. It stays
on that website, opens a few pages at most, and obeys robots.txt. If a site refuses, it is left
alone: nothing here tries to get around a block.
"""

import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.error import URLError
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser

MOST_PAGES = 12  # opened on one website
MOST_BYTES = 20_000_000
MOST_CHARACTERS = 60_000
SECONDS = 20
AGENT = "Mozilla/5.0 (compatible; menu-reader)"

MENU_WORDS = re.compile(r"menu|carte|food|drink|beverage|lunch|dinner|brunch", re.I)
UNUSUAL = re.compile(  # menus that are not what a customer normally orders from, and articles
    r"christmas|xmas|festive|new.?year|valentine|cater|event|private|party|gift|blog|/post", re.I
)
LANDING = re.compile(r"/home/?$", re.I)  # some sites open on a page that only says "Enter"
SOCIAL = ("facebook.com", "instagram.com", "tiktok.com", "linktr.ee")  # these need an account
FEWEST_NUMBERS = 3  # a page with fewer cannot hold a menu with 3 prices


@dataclass(frozen=True)
class Fetched:
    url: str  # after any redirect
    content_type: str
    body: bytes


@dataclass(frozen=True)
class MenuPage:
    url: str
    kind: str  # "pdf" or "txt"
    content: bytes


# Opens a web address. Returns None if it is missing, refused or not allowed by robots.txt.
Fetch = Callable[[str], Fetched | None]


def find_menu_pages(website: str, fetch: Fetch) -> list[MenuPage]:
    """The menu pages and PDFs on this website, in the order they are linked."""
    if not website.startswith("http") or _host(website).endswith(SOCIAL):
        return []
    pages: list[MenuPage] = []
    waiting = [(website, False)]  # (address, whether its link looked like a menu)
    seen = {_same_page(website)}
    opened = 0
    while waiting and opened < MOST_PAGES:
        url, is_menu = waiting.pop(0)
        opened += 1
        fetched = fetch(url)
        if not fetched or _host(fetched.url) != _host(website):
            continue
        if "pdf" in fetched.content_type:
            pages.append(MenuPage(fetched.url, "pdf", fetched.body))
            continue
        if "html" not in fetched.content_type:
            continue
        reader = _PageReader()
        reader.feed(fetched.body.decode("utf-8", errors="ignore"))
        text = "\n".join(reader.text)[:MOST_CHARACTERS]
        if is_menu and len(re.findall(r"\d+", text)) >= FEWEST_NUMBERS:
            pages.append(MenuPage(fetched.url, "txt", text.encode()))
        for target, words in reader.links:
            link = urldefrag(urljoin(fetched.url, target)).url
            looks_like_menu = _looks_like_menu(link, words)
            if (
                (looks_like_menu or LANDING.search(link))
                and _host(link) == _host(website)
                and _same_page(link) not in seen
            ):
                seen.add(_same_page(link))
                waiting.append((link, looks_like_menu))
    return pages


def fetch_page(url: str) -> Fetched | None:
    """Open a real web address, if the site's robots.txt allows it."""
    try:
        if not _allowed(url):
            return None
        return _open(url)
    except (URLError, HTTPException, OSError, ValueError):  # missing, refused, too slow or a broken address
        return None


def _allowed(url: str) -> bool:
    address = urlparse(url)
    robots = RobotFileParser()
    try:
        page = _open(f"{address.scheme}://{address.netloc}/robots.txt")
    except URLError:
        return True  # the site has no rules for robots
    robots.parse(page.body.decode("utf-8", errors="ignore").splitlines())
    return robots.can_fetch(AGENT, url)


def _open(url: str) -> Fetched:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=SECONDS) as answer:
        kind = answer.headers.get("Content-Type", "")
        return Fetched(answer.geturl(), kind.lower(), answer.read(MOST_BYTES))


def _looks_like_menu(link: str, words: str) -> bool:
    described = f"{urlparse(link).path} {words}"
    return bool(MENU_WORDS.search(described)) and not UNUSUAL.search(described)


def _host(url: str) -> str:
    return urlparse(url).netloc.lower().removeprefix("www.")


def _same_page(url: str) -> tuple[str, str, str]:
    address = urlparse(url)
    return _host(url), address.path.rstrip("/"), address.query


class _PageReader(HTMLParser):
    """Collects the words on a page, and each link with the words inside it."""

    HIDDEN = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._hidden = 0
        self._in_link = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.HIDDEN:
            self._hidden += 1
        elif tag == "a" and (target := dict(attrs).get("href")):
            self.links.append((target, ""))
            self._in_link = True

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
