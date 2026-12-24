"""`make menu-images`: draw the 100 menus with known prices that test menu reading.

This was run once. The images and `answers.yaml` are committed, and must not be drawn again to
get a better score. It needs a Mac, for its fonts and its text recognition (the baseline).

Half the menus are clean. The others have one fault each, copied from faults seen on real trial
photos: blur, a tilted board, glare, or a font that is hard to read. All prices stay readable.
"""

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from random import Random

import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from nettworth.menus import Stated

FOLDER = Path(__file__).parent.parent / "eval" / "menus" / "generated"
SEED = 6
FAULTS = ["blur"] * 13 + ["tilt"] * 13 + ["glare"] * 12 + ["unusual font"] * 12
CLEAN = 50
KEPT_ASIDE_EVERY = 5  # every fifth clean and every fifth distorted menu: 20 in all

WIDTH, HEIGHT = 1200, 1600  # the size of the trial photos
MARGIN = 80

SYSTEM, EXTRA = Path("/System/Library/Fonts"), Path("/System/Library/Fonts/Supplemental")
FONTS = [
    *(SYSTEM / name for name in ("Helvetica.ttc", "Avenir.ttc", "Palatino.ttc")),
    *(EXTRA / name for name in ("Arial.ttf", "Georgia.ttf", "GillSans.ttc", "Verdana.ttf")),
]
UNUSUAL_FONTS = [
    *(SYSTEM / name for name in ("MarkerFelt.ttc", "Noteworthy.ttc")),
    *(EXTRA / name for name in ("Chalkduster.ttf", "Bradley Hand Bold.ttf", "Luminari.ttf")),
    *(EXTRA / name for name in ("Apple Chancery.ttf", "Brush Script.ttf", "Herculanum.ttf")),
]
CHINESE_FONT = SYSTEM / "STHeiti Medium.ttc"

# Background, text, and the colour of headings and prices.
COLOURS = [
    ("#fffdf5", "#222222", "#a02020"),
    ("#ffffff", "#111111", "#111111"),
    ("#1d1d1f", "#f2f2f2", "#ffcc33"),
    ("#f7d046", "#2b1a00", "#b00000"),
    ("#8c1414", "#fff4dc", "#ffe08a"),
    ("#20402f", "#f4f1e4", "#f4f1e4"),
]

SIZES = [("Small", "Large"), ("Small", "Medium", "Large"), ("Half", "Full")]
SERVICE_ONLY = "Prices include GST, subject to 10% service charge"
NOTES = {
    Stated.NETT: ["All prices are nett", "Prices are inclusive of GST. No service charge"],
    Stated.ADDED: [
        "Prices are subject to 10% service charge and prevailing GST",
        "All prices are subject to 10% service charge & 9% GST",
        SERVICE_ONLY,
        "All prices ++",
    ],
    Stated.NOTHING: ["", "", "No outside food please", "Closed on Mondays", "Self-service"],
}

# Name, Chinese name if it has one, and the lowest and highest price in dollars.
Food = tuple[str, str, float, float]
STALL: list[Food] = [
    ("Fishball Noodle", "鱼圆面", 4, 7),
    ("Minced Meat Noodle", "肉脞面", 4.5, 8),
    ("Prawn Noodle Soup", "虾面汤", 5, 9),
    ("Wanton Mee", "云吞面", 4, 7.5),
    ("Duck Rice", "鸭饭", 4.5, 8),
    ("Curry Chicken Rice", "咖喱鸡饭", 4.5, 7.5),
    ("Sliced Fish Soup", "鱼片汤", 5.5, 9),
    ("Fried Fish Bee Hoon", "炸鱼米粉", 5.5, 9.5),
    ("Claypot Tofu", "砂煲豆腐", 6, 12),
    ("Carrot Cake (Black)", "黑菜头粿", 4, 7),
    ("Carrot Cake (White)", "白菜头粿", 4, 7),
    ("Fried Oyster Omelette", "蚝煎", 5, 12),
    ("Hokkien Mee", "福建面", 5, 10),
    ("Char Kway Teow", "炒粿条", 4.5, 8),
    ("Bak Kut Teh", "肉骨茶", 6.5, 11),
    ("Braised Peanuts", "卤花生", 1.5, 3),
    ("Salted Vegetable", "咸菜", 1.5, 3.5),
    ("Braised Egg", "卤蛋", 0.8, 1.5),
    ("Dough Fritter", "油条", 1.2, 2.5),
    ("White Rice", "白饭", 0.5, 1.2),
    ("Barley Water", "薏米水", 1.2, 2.5),
    ("Lime Juice", "酸柑汁", 1.5, 3),
    ("Chin Chow Drink", "仙草水", 1.3, 2.5),
    ("Yam Ring", "佛钵", 12, 25),
]
CAFE: list[Food] = [
    ("Americano", "", 3.5, 6),
    ("Cappuccino", "", 4.5, 7.5),
    ("Flat White", "", 4.5, 7.5),
    ("Mocha", "", 5, 8.5),
    ("Houjicha", "", 5, 8),
    ("English Breakfast Tea", "", 4, 8),
    ("Chai", "", 5, 8),
    ("Avocado Toast", "", 11, 19),
    ("Eggs Benedict", "", 15, 25),
    ("Truffle Fries", "", 9, 16),
    ("Granola Bowl", "", 9.5, 16),
    ("Banana Bread", "", 4.5, 8),
    ("Carrot Walnut Cake", "", 7, 11),
    ("Burnt Cheesecake", "", 8, 12.5),
    ("Almond Croissant", "", 5, 8),
    ("Mushroom Soup", "", 7, 14),
    ("Smoked Salmon Bagel", "", 13, 21),
    ("Pancake Stack", "", 13, 22),
]
RESTAURANT: list[Food] = [
    ("Caesar Salad", "", 13, 22),
    ("Burrata with Tomato", "", 19, 32),
    ("Seafood Chowder", "", 11, 19),
    ("Prawn Aglio Olio", "", 18, 32),
    ("Beef Lasagne", "", 19, 30),
    ("Wild Mushroom Risotto", "", 20, 32),
    ("Fish and Chips", "", 18, 29),
    ("Grilled Sea Bass", "", 26, 42),
    ("Lamb Shank", "", 29, 46),
    ("Ribeye Steak 250g", "", 38, 68),
    ("Margherita Pizza", "", 17, 28),
    ("Pork Ribs", "", 24, 42),
    ("Garlic Bread", "", 6, 12),
    ("Tiramisu", "", 10, 16),
    ("Panna Cotta", "", 9, 15),
    ("House Red Wine", "", 12, 19),
    ("Draught Lager", "", 10, 17),
    ("Sparkling Water", "", 5, 10),
]
MENUS = [("Food Stall", STALL), ("Cafe", CAFE), ("Kitchen & Bar", RESTAURANT)]
DESCRIPTIONS = [
    "made fresh every day",
    "served with house pickles",
    "contains nuts",
    "our chef's favourite",
    "limited to 30 a day",
]


@dataclass(frozen=True)
class Row:
    """One line of a menu: a dish with one price, or one for each size."""

    name: str
    chinese: str
    description: str
    prices: tuple[str, ...]  # in dollars and cents, such as "4.50"


@dataclass(frozen=True)
class Menu:
    title: str
    rows: list[Row]
    sizes: tuple[str, ...]  # empty if every dish has one price
    slashes: bool  # print sizes as "$5 / $8 / $10" with no size names
    note: str
    charges: Stated

    def dishes(self) -> list[list[str]]:
        """The right answer: every name with its price, written the way the AI is told to."""
        if not self.sizes:
            return [[row.name, row.prices[0]] for row in self.rows]
        return [
            [f"{row.name} ({size})", price]
            for row in self.rows
            for size, price in zip(self.sizes, row.prices, strict=True)
        ]


def main() -> None:
    if (FOLDER / "answers.yaml").exists():
        raise SystemExit(f"{FOLDER} already holds the test set. It must stay as it is.")
    FOLDER.mkdir(parents=True, exist_ok=True)
    answers = []
    for number, fault in enumerate([""] * CLEAN + FAULTS):
        random = Random(f"{SEED}-{number}")
        menu = make_menu(random)
        image = f"{number + 1:03}.jpg"
        draw(menu, fault, random).save(FOLDER / image, quality=72)
        answers.append(
            {
                "image": image,
                "distortion": fault,
                "kept_aside": number % KEPT_ASIDE_EVERY == KEPT_ASIDE_EVERY - 1,
                "charges": str(menu.charges),
                "dishes": menu.dishes(),
                "baseline": [],
            }
        )
    for answer, lines in zip(answers, recognise_text(FOLDER), strict=True):
        answer["baseline"] = prices_at_line_ends(lines)
    text = yaml.safe_dump(answers, allow_unicode=True, sort_keys=False, default_flow_style=None)
    (FOLDER / "answers.yaml").write_text(text, encoding="utf-8")
    print(f"{len(answers)} menus written to {FOLDER}")


def make_menu(random: Random) -> Menu:
    title, foods = random.choice(MENUS)
    sizes = random.choice(SIZES) if random.random() < 0.4 else ()
    slashes = len(sizes) == 3 and random.random() < 0.5
    chinese, described = random.random() < 0.6, not sizes and random.random() < 0.4
    whole_dollars = random.random() < 0.2
    rows = []
    for name, chinese_name, low, high in random.sample(foods, random.randint(8, 16)):
        price = random.uniform(low, high)
        prices = []
        for _ in sizes or ("only",):
            step = 1 if whole_dollars and price > 2 else 0.1 if price < 10 else 0.5
            prices.append(f"{max(round(price / step) * step, 0.5):.2f}")
            price = price * random.uniform(1.2, 1.5) + 0.5
        description = random.choice(DESCRIPTIONS) if described and random.random() < 0.5 else ""
        rows.append(Row(name, chinese_name if chinese else "", description, tuple(prices)))
    charges = random.choice([Stated.NOTHING, Stated.NOTHING, Stated.NETT, Stated.ADDED])
    note = random.choice(NOTES[charges])
    if note == SERVICE_ONLY:  # its own kind of charge since 24 December 2026
        charges = Stated.SERVICE
    return Menu(title, rows, sizes, slashes, note, charges)


def draw(menu: Menu, fault: str, random: Random) -> Image.Image:
    paper, ink, accent = random.choice(COLOURS)
    font = random.choice(UNUSUAL_FONTS if fault == "unusual font" else FONTS)
    image = Image.new("RGB", (WIDTH, HEIGHT), paper)
    _write(ImageDraw.Draw(image), menu, font, ink, accent, random)
    if fault == "blur":
        return image.filter(ImageFilter.GaussianBlur(random.uniform(2, 3.2)))
    if fault == "tilt":
        return _tilt(image, random)
    if fault == "glare":
        return _glare(image, random)
    return image


def _write(
    pen: ImageDraw.ImageDraw, menu: Menu, font: Path, ink: str, accent: str, random: Random
) -> None:
    pen.text((MARGIN, 60), menu.title.upper(), accent, ImageFont.truetype(font, 72))
    row_height = min(105, (HEIGHT - 340) // len(menu.rows))
    size = min(40, int(row_height * 0.5))
    words, small = ImageFont.truetype(font, size), ImageFont.truetype(font, int(size * 0.65))
    chinese = ImageFont.truetype(CHINESE_FONT, int(size * 0.85))
    # Some boards print prices a little lower than their dish, which makes rows easy to mix up.
    drop = random.choice([0, 0, int(row_height * 0.25)])
    dollar = random.choice(["$", "$", ""])
    described = any(row.description for row in menu.rows)
    numbered, dotted = random.random() < 0.3, random.random() < 0.4
    dotted = dotted and not menu.sizes and not described
    columns = 1 if menu.slashes else max(len(menu.sizes), 1)
    rights = [WIDTH - MARGIN - 150 * (columns - 1 - i) for i in range(columns)]

    if menu.sizes and not menu.slashes:
        for right, name in zip(rights, menu.sizes, strict=True):
            pen.text((right, 175), name, accent, small, anchor="ra")
    for i, row in enumerate(menu.rows):
        y = 220 + i * row_height
        name = f"{i + 1}. {row.name}" if numbered else row.name
        pen.text((MARGIN, y), name, ink, words)
        end = MARGIN + pen.textlength(name, words)
        if row.chinese:
            pen.text((end + 18, y + 4), row.chinese, ink, chinese)
            end += 18 + pen.textlength(row.chinese, chinese)
        if row.description:
            pen.text((MARGIN + 10, y + size * 1.15), row.description, ink, small)
        prices = [f"{dollar}{_as_printed(price, random)}" for price in row.prices]
        if menu.slashes:
            prices = [" / ".join(prices)]
        for right, price in zip(rights, prices, strict=True):
            pen.text((right, y + drop), price, accent, words, anchor="ra")
        if dotted:
            start = rights[0] - pen.textlength(prices[0], words) - 20
            for x in range(int(end) + 20, int(start), 16):
                pen.ellipse((x, y + drop + size * 0.8, x + 3, y + drop + size * 0.8 + 3), ink)
    pen.text((WIDTH // 2, HEIGHT - 70), menu.note, ink, ImageFont.truetype(font, 30), anchor="mm")


def _as_printed(price: str, random: Random) -> str:
    """Menus write $5.00 as "5.00" or "5"."""
    return price.removesuffix(".00") if random.random() < 0.3 else price


def _tilt(image: Image.Image, random: Random) -> Image.Image:
    """Photographed from one side: the far edge is smaller, and the lines slope."""
    far = random.uniform(0.6, 0.75)  # the far edge's height, as a share of the near edge's
    gap = HEIGHT * (1 - far)
    top = gap * random.uniform(0.1, 0.9)
    corners = [(60.0, 20.0), (WIDTH - 60.0, top), (WIDTH - 60.0, top + HEIGHT * far)]
    corners.append((60.0, HEIGHT - 20.0))
    if random.random() < 0.5:  # the left edge is the far one
        left = [(WIDTH - x, y) for x, y in corners]
        corners = [left[1], left[0], left[3], left[2]]
    wall = Image.new("RGB", image.size, "#6d655c")
    flat = image.convert("RGBA").transform(
        image.size,
        Image.Transform.PERSPECTIVE,
        _perspective(corners, [(0, 0), (WIDTH, 0), (WIDTH, HEIGHT), (0, HEIGHT)]),
        Image.Resampling.BICUBIC,
    )
    wall.paste(flat, (0, 0), flat)
    return wall.rotate(random.uniform(-4, 4), Image.Resampling.BICUBIC, fillcolor="#6d655c")


def _perspective(new: list[tuple[float, float]], old: list[tuple[float, float]]) -> list[float]:
    """The 8 numbers Pillow needs to move the `old` corners to the `new` ones.

    Each corner gives 2 equations, so 4 corners give 8, which are solved by elimination: use each
    equation in turn to remove one unknown from all the others.
    """
    rows: list[list[float]] = []
    for (x, y), (u, v) in zip(new, old, strict=True):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    for i in range(8):
        best = max(range(i, 8), key=lambda r: abs(rows[r][i]))
        rows[i], rows[best] = rows[best], rows[i]
        rows[i] = [value / rows[i][i] for value in rows[i]]
        for r in range(8):
            if r != i:
                rows[r] = [a - rows[r][i] * b for a, b in zip(rows[r], rows[i], strict=True)]
    return [row[8] for row in rows]


def _glare(image: Image.Image, random: Random) -> Image.Image:
    """One or two soft white patches, as from a ceiling light on a glossy board."""
    mask = Image.new("L", image.size, 0)
    pen = ImageDraw.Draw(mask)
    for _ in range(random.randint(1, 2)):
        x, y = random.randint(200, WIDTH - 100), random.randint(300, HEIGHT - 300)
        across, down = random.randint(150, 300), random.randint(90, 220)
        pen.ellipse((x - across, y - down, x + across, y + down), int(255 * 0.65))
    mask = mask.filter(ImageFilter.GaussianBlur(45))
    return Image.composite(Image.new("RGB", image.size, "white"), image, mask)


# The baseline: macOS text recognition, printing each piece of text with its place in the image.
RECOGNISE = """
import Foundation
import Vision
for path in CommandLine.arguments.dropFirst() {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
    let found = (request.results ?? []).map { piece -> [String: Any] in
        let box = piece.boundingBox
        return ["text": piece.topCandidates(1).first?.string ?? "", "x": box.minX,
                "y": 1 - box.midY, "height": box.height]
    }
    print(String(data: try JSONSerialization.data(withJSONObject: found), encoding: .utf8)!)
}
"""


def recognise_text(folder: Path) -> list[list[str]]:
    """The lines of text in every image, in order of file name."""
    images = sorted(str(path) for path in folder.glob("*.jpg"))
    done = subprocess.run(
        ["swift", "-", *images], input=RECOGNISE, capture_output=True, text=True, check=True
    )
    return [_lines(json.loads(found)) for found in done.stdout.splitlines()]


def _lines(pieces: list[dict[str, float | str]]) -> list[str]:
    """Join pieces of text at about the same height into lines, read left to right."""
    lines: list[list[dict[str, float | str]]] = []
    for piece in sorted(pieces, key=lambda piece: float(piece["y"])):
        last = lines[-1][-1] if lines else None
        if last and float(piece["y"]) - float(last["y"]) < float(last["height"]) / 2:
            lines[-1].append(piece)
        else:
            lines.append([piece])
    return [
        " ".join(str(piece["text"]) for piece in sorted(line, key=lambda piece: float(piece["x"])))
        for line in lines
    ]


def prices_at_line_ends(lines: list[str]) -> list[list[str]]:
    """The baseline's rule: numbers that end a line are the prices of the words before them."""
    price = r"\$?\d+(?:\.\d\d?)?"
    found = []
    for line in lines:
        match = re.fullmatch(
            rf"(?:\d+\. ?)?(.*[^\W\d].*?)[\s.·…]+({price}(?:[ /]+{price})*)", line
        )
        if match:
            prices = re.findall(r"\d+(?:\.\d+)?", match[2])
            for i, number in enumerate(prices, 1):
                name = f"{match[1]} ({i})" if len(prices) > 1 else match[1]
                found.append([name, f"{float(number):.2f}"])
    return found


if __name__ == "__main__":
    main()
