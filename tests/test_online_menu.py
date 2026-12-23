"""Seam 16: finding menu pages on a place's own website, with the web replaced by set pages."""

from collections.abc import Mapping

from nettworth.online_menu import Fetched, find_menu_pages

SITE = "https://cafe.example"


class FakeWeb:
    """Serves set pages. Anything else is missing. Keeps a list of what was opened."""

    def __init__(self, pages: Mapping[str, str | bytes]) -> None:
        self.pages = pages
        self.opened: list[str] = []

    def __call__(self, url: str) -> Fetched | None:
        self.opened.append(url)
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


def test_never_leaves_the_website() -> None:
    home = link("https://blog.example/menu", "Menu") + link("//www.cafe.example/menu", "Menu")
    web = FakeWeb({"/": home})
    found(web)
    assert web.opened == [SITE + "/", "https://www.cafe.example/menu"]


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
