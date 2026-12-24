"""Seam 16: finding menu pages on a place's own website, with the web replaced by set pages."""

from collections.abc import Iterator, Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import ClassVar

import pytest

from nettworth.online_menu import Fetched, fetch_page, find_menu_pages

SITE = "https://cafe.example"


class FakeWeb:
    """Serves set pages. Anything else is missing. Keeps a list of what was opened."""

    def __init__(
        self, pages: Mapping[str, str | bytes], images: Mapping[str, bytes] | None = None
    ) -> None:
        self.pages, self.images = pages, images or {}
        self.opened: list[str] = []

    def __call__(self, url: str) -> Fetched | None:
        self.opened.append(url)
        if image := self.images.get(url.removeprefix(SITE)):
            return Fetched(url, "image/png" if url.endswith("png") else "image/jpeg", image)
        page = self.pages.get(url.removeprefix(SITE))
        if page is None:
            return None
        if isinstance(page, bytes):
            return Fetched(url, "application/pdf", page)
        return Fetched(url, "text/html; charset=utf-8", page.encode())


def link(to: str, text: str) -> str:
    return f'<a href="{to}"><b>{text}</b></a>'


PRICES = "<script>var x = 99</script><p>Laksa</p><p>10.00</p><p>Satay 8</p><p>Kopi 2</p>"


def found(web: FakeWeb, website: str = SITE + "/") -> list[str]:
    return [page.url.removeprefix(SITE) for page in find_menu_pages(website, web)]


def test_finds_menu_pages_and_pdfs_by_their_address_or_their_words() -> None:
    home = link("/food-menu/", "Eat") + link("/files/a1.pdf", "MENU") + link("/about", "About us")
    web = FakeWeb({"/": home, "/food-menu/": PRICES, "/files/a1.pdf": b"%PDF", "/about": PRICES})
    assert found(web) == ["/food-menu/", "/files/a1.pdf"]
    assert SITE + "/about" not in web.opened


def test_a_link_to_the_menu_itself_is_read() -> None:
    web = FakeWeb({"/eat": PRICES})
    assert found(web, SITE + "/eat") == []
    [page] = find_menu_pages(SITE + "/eat", web, is_menu=True)
    assert page.url == SITE + "/eat"


def test_a_link_to_the_menu_itself_does_not_lead_to_another_outlets() -> None:
    clear = "<p>Laksa $10</p><p>Satay $8</p><p>Kopi $2</p>"
    pages = {"/menu/cbd": clear + link("/menu/east", "Our East menu"), "/menu/east": clear}
    pages["/menus"] = link("/menu/cbd", "CBD menu")
    web = FakeWeb(pages)
    assert [one.url for one in find_menu_pages(SITE + "/menu/cbd", web, is_menu=True)] == [
        SITE + "/menu/cbd"
    ]
    assert SITE + "/menu/cbd" in [
        one.url for one in find_menu_pages(SITE + "/menus", web, is_menu=True)
    ]


def test_gives_the_words_of_a_web_page_without_its_code() -> None:
    web = FakeWeb({"/": link("/menu", "Menu"), "/menu": PRICES})
    (page,) = find_menu_pages(SITE + "/", web)
    assert page.kind == "txt"
    text = page.content.decode()
    assert "Laksa" in text and "10.00" in text and "var x" not in text


def test_follows_a_landing_page_and_a_menu_page_that_links_to_pdfs() -> None:
    web = FakeWeb(
        {
            "/": link("/home", "Enter"),
            "/home": link("/menu", "See more"),
            "/menu": link("/dinner.pdf", "Download"),
            "/dinner.pdf": b"%PDF",
        }
    )
    assert found(web) == ["/dinner.pdf"]


def test_a_link_that_is_not_an_address_is_skipped() -> None:
    web = FakeWeb({"/": link("http://[menu]", "Menu") + link("/menu", "Menu"), "/menu": PRICES})
    assert found(web) == ["/menu"]


def test_leaves_out_menus_that_are_not_the_usual_one() -> None:
    home = "".join(
        link(to, text)
        for to, text in [
            ("/christmas-menu", "Menu"),
            ("/x.pdf", "Festive menu"),
            ("/menu2", "Catering menu"),
            ("/private-dining", "Private dining menu"),
        ]
    )
    assert found(FakeWeb({"/": home, "/christmas-menu": PRICES, "/menu2": PRICES})) == []


def test_opens_a_menu_linked_on_another_site_but_goes_no_further() -> None:
    web = FakeWeb(
        {
            "/": link("https://files.example/x", "Our menu") + link("//www.cafe.example/m", "Food")
            + link("https://news.example/food-review", "Read"),
            "https://files.example/x": PRICES + link("https://files.example/menu", "Menu"),
        }
    )  # fmt: skip
    assert found(web) == ["https://files.example/x"]
    assert not {"https://news.example/food-review", "https://files.example/menu"} & set(web.opened)


def test_reads_pictures_on_a_menu_page_that_has_no_prices_in_its_words() -> None:
    menu = '<p>Call 6015 0591</p><img src="/a.jpg"><img src="/icon.jpg"><img src="/b.png">'
    menu += '<img src="https://www.facebook.com/tr?id=1">'
    big = b"x" * 200_000
    web = FakeWeb(
        {"/": link("/menu", "Menu") + '<img src="/front.jpg">', "/menu": menu},
        images={"/a.jpg": big, "/icon.jpg": b"small", "/b.png": big, "/front.jpg": big},
    )
    pages = find_menu_pages(SITE + "/", web)
    kinds = {page.url.removeprefix(SITE): page.kind for page in pages}
    assert kinds == {"/a.jpg": "jpg", "/b.png": "png"}
    assert SITE + "/front.jpg" not in web.opened
    assert not any("facebook" in url for url in web.opened)


def test_opens_only_so_many_pictures() -> None:
    names = [f"/{n}.jpg" for n in range(50)]
    menu = "".join(f'<img src="{name}">' for name in names)
    web = FakeWeb(
        {"/": link("/menu", "Menu"), "/menu": menu}, images=dict.fromkeys(names, b"x" * 200_000)
    )
    assert found(web) == names[:30]


def test_pictures_are_ignored_if_the_words_already_have_prices() -> None:
    page = PRICES + "<p>$3</p><p>$4</p><p>$5</p><img src='/a.jpg'>"
    web = FakeWeb({"/": link("/menu", "Menu"), "/menu": page}, images={"/a.jpg": b"x" * 200_000})
    assert found(web) == ["/menu"]


def test_asks_wix_for_the_full_size_picture_instead_of_the_small_one() -> None:
    small = "https://static.wixstatic.com/media/m~mv2.jpg/v1/fit/w_480,h_680/m~mv2.jpg"
    full = "https://static.wixstatic.com/media/m~mv2.jpg"
    web = FakeWeb(
        {"/": link("/menu", "Menu"), "/menu": f'<img src="{small}">'},
        images={full: b"x" * 200_000},
    )
    assert found(web) == [full]


def test_opens_each_page_once_and_only_a_few_in_all() -> None:
    home = "".join(link(f"/menu/{n}#top", "Menu") + link(f"/menu/{n}", "Menu") for n in range(50))
    web = FakeWeb({"/": home, **{f"/menu/{n}": PRICES for n in range(50)}})
    found(web)
    assert len(web.opened) == len(set(web.opened)) <= 12


def test_social_media_and_missing_websites_are_not_opened() -> None:
    web = FakeWeb({})
    for website in ("", "https://www.facebook.com/cafe", "http://instagram.com/cafe"):
        assert found(web, website) == []
    assert web.opened == []


def test_a_menu_page_with_no_numbers_is_left_out() -> None:
    web = FakeWeb({"/": link("/menu", "Menu"), "/menu": "<img src='menu.jpg'>"})
    assert found(web) == []


def test_opens_a_link_that_goes_straight_to_a_picture_of_the_menu() -> None:
    web = FakeWeb({"/": link("/menu.jpg", "Menu")}, images={"/menu.jpg": b"x" * 200_000})
    assert found(web) == ["/menu.jpg"]


def test_a_file_on_this_computer_is_never_opened(tmp_path: Path) -> None:
    secret = tmp_path / "photo.jpg"
    secret.write_bytes(b"x")
    assert fetch_page(secret.as_uri()) is None


class Site(BaseHTTPRequestHandler):
    """A real local website: /robots.txt answers with `robots`, and /away redirects elsewhere."""

    robots = 404
    opened: ClassVar[list[str]] = []

    def do_GET(self) -> None:
        self.opened.append(self.path)
        away = self.path == "/away"
        self.send_response(self.robots if self.path == "/robots.txt" else 302 if away else 200)
        if away:
            self.send_header("Location", f"http://localhost:{self.server.server_port}/other")  # type: ignore[attr-defined]
        if self.path == "/dated":
            self.send_header("Last-Modified", "Thu, 03 Dec 2026 03:57:43 GMT")
        self.end_headers()
        if self.path == "/big":
            self.wfile.write(b"x" * 11)

    def log_message(self, *_: object) -> None:
        pass


@pytest.fixture
def site() -> Iterator[str]:
    Site.robots, Site.opened[:] = 404, []
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize(("robots", "opens"), [(404, True), (403, True), (429, False), (500, False)])
def test_a_site_whose_robots_rules_cannot_be_read_follows_the_standard(
    site: str, robots: int, opens: bool
) -> None:
    Site.robots = robots
    assert (fetch_page(site + "/menu") is not None) == opens
    assert ("/menu" in Site.opened) == opens


def test_a_redirect_to_another_site_is_not_followed(site: str) -> None:
    assert fetch_page(site + "/away") is None
    assert "/other" not in Site.opened


def test_gives_the_date_a_page_was_last_changed(site: str) -> None:
    dated, undated = fetch_page(site + "/dated"), fetch_page(site + "/menu")
    assert dated and dated.updated == "2026-12-03"
    assert undated and undated.updated is None


def test_a_file_too_big_to_read_whole_is_not_used_cut_short(
    site: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("nettworth.online_menu.MOST_BYTES", 10)
    assert fetch_page(site + "/big") is None
