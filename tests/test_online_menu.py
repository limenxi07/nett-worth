"""Seam 16: finding menu pages on a place's own website, with the web replaced by set pages."""

from collections.abc import Mapping

from nettworth.online_menu import Fetched, find_menu_pages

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
    big = b"x" * 200_000
    web = FakeWeb(
        {"/": link("/menu", "Menu") + '<img src="/front.jpg">', "/menu": menu},
        images={"/a.jpg": big, "/icon.jpg": b"small", "/b.png": big, "/front.jpg": big},
    )
    pages = find_menu_pages(SITE + "/", web)
    kinds = {page.url.removeprefix(SITE): page.kind for page in pages}
    assert kinds == {"/a.jpg": "jpg", "/b.png": "png"}
    assert SITE + "/front.jpg" not in web.opened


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
