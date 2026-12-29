"""Writes docs/user-guide.docx, a short summary of what the live site does. Run it with `make guide`.

The words are here, and the counts come from the published data. Describe only what visitors can use
now: nothing planned, and nothing that was removed.
"""

import json
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DOCS = Path(__file__).parent
PLACES = json.loads((DOCS.parent / "app/public/data/places.json").read_text())["places"]
SITE = "https://nett-worth.pages.dev"
INK, SOFT = RGBColor(0x14, 0x21, 0x3D), RGBColor(0x5B, 0x64, 0x78)
WIDTHS = [Cm(3.4), Cm(10.4), Cm(3.2)]


def long_date(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def of_all(known) -> str:
    """Such as "17 of 20", for the places where `known` is true."""
    return f"{sum(bool(known(place)) for place in PLACES)} of {len(PLACES)}"


VOUCHERS = ("On official list", "Reviews say yes")
HOURS_FROM = long_date(date.fromisoformat(min(place["basics_updated"] for place in PLACES)[:10]))

FIND = [
    ("Map and list", "Every place is on a map and in a list. Tapping a pin that stands for several places lists just those."),
    ("Starting point", "Travel times start from Raffles Place MRT, or from any station, address, postal code or your own location."),
    ("Search", "Finds places by name, or by a dish they serve."),
    ("Filters", "Open now, CDC vouchers, date night, place type, typical spend, travel time, Reviews+, aircon, and cuisine or category, such as coffee or desserts."),
    ("Sorting", "By travel time, rating or price."),
]  # fmt: skip

SHOWS = [
    ("Typical spend", "What a typical meal costs one person, as a $10 band such as “$10–20”. At a restaurant, that includes a drink if the menu prices them.", of_all(lambda p: p["spend"] and p["spend"]["band"])),
    ("Nett menu", "Each dish at the price you actually pay, with any service charge and GST included: $10.00++ shows as $11.99. Promotions are listed apart.", of_all(lambda p: p["menu"] and p["menu"]["dishes"])),
    ("Reviews+", "A stricter rating than Google’s. It averages up to 50 of the newest reviews that count, and leaves out blank ones, very short ones with no detail, and any that mention getting something in exchange.", of_all(lambda p: p["reviews_plus"] and p["reviews_plus"]["rating"] is not None)),
    ("Order this, Maybe skip", "Dishes that at least 3 reviewers clearly liked or disliked.", of_all(lambda p: p["reviews_plus"] and (p["reviews_plus"]["order_this"] or p["reviews_plus"]["maybe_skip"]))),
    ("Freebies for reviews", "A warning that a review in the last 12 months mentions something offered in exchange for a review.", of_all(lambda p: p["reviews_plus"] and p["reviews_plus"]["freebies_for_reviews"])),
    ("Travel time", "Minutes and route by MRT and on foot for a weekday at noon, the nearest station, and a link to directions.", of_all(lambda p: p["nearest_stations"])),
    ("Opening hours", "Whether it is open now, and its hours for each day.", of_all(lambda p: p["hours"])),
    ("Aircon", "Yes, No or Partial, and what the answer is based on.", of_all(lambda p: p["aircon"] and p["aircon"]["answer"] != "Unknown")),
    ("CDC vouchers", "Whether the place is on the official list, or reviews say it takes them.", of_all(lambda p: p["cdc_vouchers"] and p["cdc_vouchers"]["answer"] in VOUCHERS)),
    ("Date night", "A tag for places where at least 2 recent reviews suggest a date.", of_all(lambda p: p["date_night"])),
    ("Peak times", "When the place is usually crowded. Never live.", of_all(lambda p: p["peak_times"] and (p["peak_times"]["busiest"] or p["peak_times"]["queue_mealtimes"]))),
]  # fmt: skip

LABELS = [
    ("est.", "The menu doesn’t mention charges, so the price shown is the higher one, with service charge and GST added."),
    ("Unknown", "There isn’t enough to go on. The app says so instead of guessing, and filters say how many places they hid for this reason."),
    ("Not found on official list", "The place may still take CDC vouchers, so look for a sticker or ask."),
    ("Rough estimate", "Part of the travel time was worked out from distance alone."),
    ("Last updated", "Each group of facts has its own date. Opening hours are the ones Google showed for the week "
     f"from {HOURS_FROM}, so they may be holiday hours."),
]  # fmt: skip


def shade(cell, colour: str) -> None:
    shading = OxmlElement("w:shd")
    for name, value in (("val", "clear"), ("color", "auto"), ("fill", colour)):
        shading.set(qn(f"w:{name}"), value)
    cell._tc.get_or_add_tcPr().append(shading)


def flag_row(row, name: str) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement(name))


def link(paragraph, text: str, url: str) -> None:
    kind = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
    element = OxmlElement("w:hyperlink")
    element.set(qn("r:id"), paragraph.part.relate_to(url, kind, is_external=True))
    run = paragraph.add_run(text)
    run.font.color.rgb = RGBColor(0x1F, 0x4F, 0xB0)
    run.font.underline = True
    element.append(run._r)
    paragraph._p.append(element)


def set_font(style, size: float, colour=None, bold=None, before=0, after=0) -> None:
    style.font.name, style.font.size, style.font.bold = "Arial", Pt(size), bold
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for theme in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn(f"w:{theme}"), None)
    if colour is not None:
        style.font.color.rgb = colour
    style.paragraph_format.space_before, style.paragraph_format.space_after = Pt(before), Pt(after)


def build():
    doc = Document()
    doc.core_properties.title = "Nett Worth: user guide"
    doc.core_properties.author = "Nett Worth"
    doc.core_properties.comments = ""
    doc.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")  # Word's format requires it
    page = doc.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = page.top_margin = page.bottom_margin = Cm(2)
    set_font(doc.styles["Normal"], 11, after=6)
    set_font(doc.styles["List Bullet"], 11, after=3)
    set_font(doc.styles["Title"], 24, INK, True, after=2)
    set_font(doc.styles["Heading 1"], 14, INK, True, before=14, after=5)
    border = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if border is not None:
        doc.styles["Title"].element.pPr.remove(border)

    def labelled(items) -> None:
        for name, text in items:
            paragraph = doc.add_paragraph(style="List Bullet")
            paragraph.add_run(f"{name}: ").bold = True
            paragraph.add_run(text)

    doc.add_paragraph("Nett Worth", style="Title")
    line = doc.add_paragraph()
    link(line, SITE.removeprefix("https://"), SITE)
    line.add_run(f"  ·  The site as of {long_date(date.today())}").font.color.rgb = SOFT
    doc.add_paragraph(
        "Nett Worth is a phone-first web app that shows what a meal in the Singapore CBD really costs. "
        "It puts the full price, a stricter rating, the journey and practical details such as aircon in "
        f"one place. It’s free, needs no account, and covers {len(PLACES)} trial places around Raffles "
        "Place, Telok Ayer and Tanjong Pagar, from hawker stalls to restaurants, cafes and bars."
    )

    doc.add_heading("Finding a place", 1)
    labelled(FIND)

    doc.add_heading("What it shows for each place", 1)
    table = doc.add_table(rows=1, cols=3, style="Table Grid")
    table.alignment, table.autofit = WD_TABLE_ALIGNMENT.CENTER, False
    for cell, text in zip(table.rows[0].cells, ("Feature", "What it tells you", "Places with it now"), strict=True):
        cell.paragraphs[0].add_run(text).bold = True
        shade(cell, "E6EAF2")
    flag_row(table.rows[0], "w:tblHeader")
    for name, text, now in SHOWS:
        cells = table.add_row().cells
        cells[0].paragraphs[0].add_run(name).bold = True
        cells[1].paragraphs[0].add_run(text)
        cells[2].paragraphs[0].add_run(now)
    for row in table.rows:
        flag_row(row, "w:cantSplit")
        for cell, width in zip(row.cells, WIDTHS, strict=True):
            cell.width = width
            cell.paragraphs[0].paragraph_format.space_before = Pt(3)
            cell.paragraphs[0].paragraph_format.space_after = Pt(3)
    for column, width in zip(table.columns, WIDTHS, strict=True):
        column.width = width

    doc.add_heading("Reading the labels", 1)
    labelled(LABELS)

    doc.add_heading("Where the answers come from", 1)
    doc.add_paragraph(
        "Listings, reviews and photos come from Google Maps, menus from photos and restaurants’ own "
        "websites, walking times from OneMap, and voucher answers from GovTech’s official list or reviews. AI reads "
        "the menus and reviews; fixed rules then work out the prices, ratings and labels. The site "
        "publishes no review text, reviewer names or photos."
    )
    doc.add_paragraph(
        "Every place has a “Report an error” link, which opens a short form. It needs no account and asks "
        "for no name or contact details."
    )

    doc.add_heading("For AI agents and developers", 1)
    line = doc.add_paragraph("The same facts are published as data that anyone can read, with no account or key: ")
    link(line, "places.json", f"{SITE}/data/places.json")
    line.add_run(", its ")
    link(line, "schema", f"{SITE}/data/schema.json")
    line.add_run(" and a ")
    link(line, "plain-language guide", f"{SITE}/llms.txt")
    line.add_run(".")
    doc.add_paragraph(
        "AI assistants such as Claude can also search the places with the app’s own filters. Add "
        f"{SITE}/mcp to the assistant as a custom connector, with no sign-in."
    )
    return doc


if __name__ == "__main__":
    build().save(DOCS / "user-guide.docx")
    print("Wrote docs/user-guide.docx")
