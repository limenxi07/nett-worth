import { expect, type Page, type Route, test } from "@playwright/test";
import {
  type Aircon,
  DAYS,
  type Hours,
  type Menu,
  type PeakTimes,
  type Place,
  type ReviewsPlus,
  type Spend,
  type Vouchers,
} from "../src/places";

// Invented places. The clock is set to a Tuesday, 1 am in Singapore.
const NOW = new Date("2026-12-22T01:00:00+08:00");

const closedExcept = (hours: Partial<Hours>): Hours => ({
  ...(Object.fromEntries(DAYS.map((day) => [day, []])) as unknown as Hours),
  ...hours,
});

const reviewsPlus = (changes: Partial<ReviewsPlus>): ReviewsPlus => ({
  rating: 4,
  counted: 45,
  oldest: "2025-11-13",
  newest: "2026-12-19",
  freebies_for_reviews: false,
  order_this: ["Laksa", "Thunder Tea Rice"],
  maybe_skip: ["Chocolate Tart"],
  updated: "2026-12-22",
  ...changes,
});

const menu = (changes: Partial<Menu>): Menu => ({
  dishes: [
    { name: "Laksa (Small)", type: "Main", nett_price: 8, estimated: false, description: null },
    { name: "Iced Tea", type: "Drink", nett_price: 3.5, estimated: false, description: null },
    { name: "Laksa (Large)", type: "Main", nett_price: 11.99, estimated: false, description: null },
    { name: "Satay (Chicken)", type: "Main", nett_price: 10, estimated: false, description: null },
  ],
  charges: "Charges added",
  photo_posted: "2026-08-31",
  website: null,
  promotions: [],
  updated: "2026-12-21",
  ...changes,
});

const spend = (changes: Partial<Spend>): Spend => ({
  band: "$10–20",
  estimated: false,
  source: "From menu",
  may_have_changed: false,
  updated: "2026-12-20",
  ...changes,
});

const aircon = (changes: Partial<Aircon>): Aircon => ({
  answer: "Yes",
  review_count: 3,
  photo_count: 2,
  source: null,
  updated: "2026-12-19",
  ...changes,
});

const vouchers = (changes: Partial<Vouchers>): Vouchers => ({
  answer: "On official list",
  review_count: 0,
  date: "2026-12-18",
  ...changes,
});

const place = (id: string, name: string, changes: Partial<Place>): Place => ({
  id,
  name,
  place_type: "Restaurant",
  cuisines: null,
  categories: [],
  date_night: null,
  address: "1 Test St, #01-02, Singapore 069111",
  unit_number: "#01-02",
  lat: 1.28,
  lon: 103.846,
  google_maps: `https://www.google.com/maps/search/?api=1&query=Test&query_place_id=${id}`,
  nearest_stations: [
    { name: "Telok Ayer", walking_minutes: 3 },
    { name: "Raffles Place", walking_minutes: 6 },
  ],
  hours: null,
  basics_updated: "2026-12-23",
  reviews_plus: null,
  menu: null,
  spend: null,
  aircon: null,
  cdc_vouchers: null,
  peak_times: null,
  ...changes,
});

const LATE_BAR = place("late", "Late Bar", {
  place_type: "Bar",
  cuisines: ["Teochew", "Chinese"],
  categories: ["Coffee", "Drinks"],
  date_night: true,
  hours: closedExcept({ monday: [["18:00", "02:00"]] }),
  reviews_plus: reviewsPlus({}),
  menu: menu({}),
  spend: spend({}),
  aircon: aircon({}),
  cdc_vouchers: vouchers({}),
});
const NOODLES = place("noodles", "Test Noodles", {
  place_type: "Hawker",
  lat: 1.2766,
  hours: closedExcept({
    tuesday: [
      ["11:00", "15:00"],
      ["17:30", "21:00"],
    ],
  }),
  reviews_plus: reviewsPlus({
    rating: null,
    counted: 19,
    freebies_for_reviews: true,
    order_this: [],
    maybe_skip: [],
  }),
  aircon: aircon({ answer: "No", review_count: 0, photo_count: 0, source: "Usual for its hawker centre" }),
});
const NO_HOURS = place("nohours", "日日茶 " + "Averyveryverylongplacename".repeat(2), {
  lat: 1.2766, // exactly where Test Noodles is, as Google does with some stalls
  unit_number: null,
});
const PLACES = [LATE_BAR, NOODLES, NO_HOURS];

const TILE = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);

async function openApp(page: Page, path = "/", places = PLACES): Promise<void> {
  await page.clock.install({ time: NOW }); // it keeps running, as the map needs
  await page.route("**/data/places.json", (route) => route.fulfill({ json: { places } }));
  await page.route("https://www.onemap.gov.sg/**", (route) =>
    route.fulfill({ body: TILE, contentType: "image/png", headers: { "access-control-allow-origin": "*" } }),
  );
  await page.goto(path);
}

/** The map does not animate for people who ask for less motion, so tests need not wait for it. */
const zoomAtOnce = (page: Page) => page.emulateMedia({ reducedMotion: "reduce" });

const map = (page: Page) => page.locator(".map");
const list = (page: Page) => page.getByRole("main").getByRole("listitem");

async function expectNoSidewaysScrolling(page: Page): Promise<void> {
  const tooWide = await page.evaluate(() =>
    [document.documentElement, ...document.querySelectorAll(".scroll")]
      .filter((element) => element.scrollWidth > element.clientWidth)
      .map((element) => element.className || element.tagName),
  );
  expect(tooWide).toEqual([]);
}

test("the list shows each place with its type, cuisine, categories and status", async ({ page }) => {
  await openApp(page);
  await expect(list(page)).toHaveCount(3);
  const bar = list(page).filter({ hasText: "Late Bar" });
  await expect(bar).toContainText("Bar · Teochew · Chinese");
  await expect(bar).toContainText("Drinks (alcohol)");
  await expect(bar).toContainText("Open now"); // since 6 pm on Monday, until 2 am
  await expect(list(page).filter({ hasText: "Test Noodles" })).toContainText("Closed");
  await expect(list(page).filter({ hasText: "Test Noodles" }).locator(".kind")).toHaveText("Hawker"); // no "Unknown" cuisine
  const noHours = list(page).filter({ hasText: "日日茶" });
  await expect(noHours).toContainText("Hours unknown");
  await expect(noHours).not.toContainText("Open now");
  await expectNoSidewaysScrolling(page);
});

test("the map shows the same places, and tapping a pin opens that place", async ({ page }) => {
  await openApp(page);
  await expect(page.locator("canvas")).toBeInViewport({ ratio: 1 });
  await map(page).getByRole("link", { name: "Late Bar" }).tap();
  await expect(page.getByRole("heading", { name: "Late Bar" })).toBeVisible();
});

test("tapping a group pin shows only its places in the list", async ({ page }) => {
  await openApp(page);
  const group = map(page).getByRole("button", { name: "2 places here" });
  await group.tap();
  await expect(page.getByRole("heading", { name: "2 places here" })).toBeVisible();
  await expect(list(page)).toHaveCount(2);
  await expect(list(page).filter({ hasText: "Test Noodles" })).toContainText("#01-02");
  await expect(list(page).filter({ hasText: "Late Bar" })).toHaveCount(0);
  await expect(group).toHaveAttribute("aria-pressed", "true"); // still there, so the map did not zoom
  await expect(map(page).getByRole("link", { name: "Late Bar" })).toBeVisible();
  await expectNoSidewaysScrolling(page);

  // Both are at exactly the same spot, so the list is the only way to open one.
  await list(page).getByRole("link", { name: "Test Noodles" }).tap();
  await expect(page.getByRole("heading", { name: "Test Noodles" })).toBeVisible();
  await page.getByRole("link", { name: "Back" }).tap();
  await expect(list(page)).toHaveCount(2);

  await page.getByRole("button", { name: "Show all places" }).tap();
  await expect(list(page)).toHaveCount(3);
});

test("tapping the same group pin again shows every place", async ({ page }) => {
  await openApp(page);
  await map(page).getByRole("button", { name: "2 places here" }).tap();
  await expect(list(page)).toHaveCount(2);
  await page.waitForTimeout(600); // two quick taps would be the map's double-tap zoom
  await map(page).getByRole("button", { name: "2 places here" }).tap();
  await expect(list(page)).toHaveCount(3);
});

test("tapping a group pin while a place is open goes back to the list", async ({ page }) => {
  await zoomAtOnce(page);
  await openApp(page);
  await map(page).getByRole("link", { name: "Late Bar" }).tap();
  await expect(page.getByRole("article")).toBeVisible();
  for (let tap = 0; tap < 3; tap++) {
    await map(page).getByRole("button", { name: "Zoom out" }).tap();
  }
  await map(page).getByRole("button", { name: "2 places here" }).tap();
  await expect(page.getByRole("article")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "places here" })).toBeVisible();
});

test("a tap on a pin counts even while the map is still zooming", async ({ page }) => {
  await openApp(page, "/", [NOODLES, NO_HOURS]); // one spot, so their pin stays in the middle
  const group = map(page).getByRole("button", { name: "2 places here" });
  await expect(group).toBeVisible();
  await map(page).getByRole("button", { name: "Zoom out" }).tap();
  await group.tap({ force: true }); // without waiting for the zoom to end
  await expect(page.getByRole("heading", { name: "2 places here" })).toBeVisible();
});

test("zooming until a group splits shows every place again", async ({ page }) => {
  await zoomAtOnce(page);
  await openApp(page);
  await expect(map(page).getByRole("link", { name: "Late Bar" })).toBeVisible();
  for (let tap = 0; tap < 4; tap++) {
    await map(page).getByRole("button", { name: "Zoom out" }).tap();
  }
  await map(page).getByRole("button", { name: "3 places here" }).tap();
  await expect(page.getByRole("heading", { name: "3 places here" })).toBeVisible();
  for (let tap = 0; tap < 4; tap++) {
    await map(page).getByRole("button", { name: "Zoom in" }).tap();
  }
  await expect(page.getByRole("heading", { name: "3 places", exact: true })).toBeVisible();
});

test("opening a place from the list shows its details and marks its pin", async ({ page }) => {
  await openApp(page);
  await list(page).getByRole("link", { name: "Test Noodles" }).tap();
  const details = page.getByRole("article");
  await expect(details).toContainText("Hawker");
  await expect(details).not.toContainText("Cuisine");
  await expect(details).toContainText("1 Test St, #01-02, Singapore 069111");
  await expect(details.getByRole("link", { name: "Open in Google Maps" })).toHaveAttribute(
    "href",
    NOODLES.google_maps,
  );
  await expect(details.getByRole("row", { name: "tuesday" })).toContainText("11 am – 3 pm5:30 pm – 9 pm");
  await expect(details.getByRole("row", { name: "monday" })).toContainText("Closed");
  await expect(details).toContainText("last updated 23 December 2026");
  await expect(map(page).getByRole("link", { name: "Test Noodles" })).toHaveAttribute(
    "aria-current",
    "true",
  );
  await expectNoSidewaysScrolling(page);

  await page.goBack();
  await expect(list(page)).toHaveCount(3);
});

test("a place with no hours says Unknown and never Open now", async ({ page }) => {
  await openApp(page, "/#/places/nohours"); // a shared link opens the place directly
  const details = page.getByRole("article");
  await expect(details).toContainText("Opening hours Unknown");
  await expect(details).not.toContainText("Open now");
  await expectNoSidewaysScrolling(page);
});

test("a place shows Reviews+ with its count, dates and last update", async ({ page }) => {
  await openApp(page, "/#/places/late");
  const reviews = page.getByRole("region", { name: "Reviews+" });
  await expect(reviews).toContainText("4.0 out of 5");
  await expect(reviews).toContainText("From 45 reviews, 13 Nov 2025 to 19 Dec 2026");
  await expect(reviews).toContainText("last updated 22 December 2026");
  await expect(reviews.getByText("Freebies for reviews", { exact: true })).toHaveCount(0);
  await expectNoSidewaysScrolling(page);
});

test("a place lists dishes to order and to skip, by name only", async ({ page }) => {
  await openApp(page, "/#/places/late");
  await expect(page.getByRole("list", { name: "Order this" }).getByRole("listitem")).toHaveText([
    "Laksa",
    "Thunder Tea Rice",
  ]);
  await expect(page.getByRole("list", { name: "Maybe skip" }).getByRole("listitem")).toHaveText([
    "Chocolate Tart",
  ]);
});

test("too few reviews say Not enough data, with no number", async ({ page }) => {
  await openApp(page, "/#/places/noodles");
  const reviews = page.getByRole("region", { name: "Reviews+" });
  await expect(reviews).toContainText("Not enough data");
  await expect(reviews).not.toContainText("out of 5");
  await expect(reviews).not.toContainText("19 reviews");
  await expect(reviews.getByText("Freebies for reviews", { exact: true })).toBeVisible();
  await expect(reviews.locator("details")).toBeVisible();
  await expect(reviews).not.toContainText(/Order this|Maybe skip|Dishes to order|dish mentions/);
});

test("an empty dish list is left out if the other has a dish", async ({ page }) => {
  const oneList = { ...LATE_BAR, reviews_plus: reviewsPlus({ maybe_skip: [] }) };
  await openApp(page, "/#/places/late", [oneList]);
  await expect(page.getByRole("list", { name: "Order this" })).toBeVisible();
  await expect(page.getByRole("article")).not.toContainText("Maybe skip");
});

test("dishes nobody has looked for are Unknown", async ({ page }) => {
  const unread = { ...LATE_BAR, reviews_plus: reviewsPlus({ order_this: null, maybe_skip: null }) };
  await openApp(page, "/#/places/late", [unread]);
  const reviews = page.getByRole("region", { name: "Reviews+" });
  await expect(reviews).toContainText("4.0 out of 5");
  await expect(reviews).toContainText("Dishes to order or skip: Unknown");
});

test("a place whose reviews were never read says Unknown", async ({ page }) => {
  await openApp(page, "/#/places/nohours");
  const reviews = page.getByRole("region", { name: "Reviews+" });
  await expect(reviews).toContainText("Unknown");
  await expect(reviews).not.toContainText(/Not enough|last updated/);
});

test("How Reviews+ works explains what is left out", async ({ page }) => {
  await openApp(page, "/#/places/late");
  const reviews = page.getByRole("region", { name: "Reviews+" });
  await expect(reviews.getByText("at least 3 reviewers")).toBeHidden();
  await reviews.getByText("How Reviews+ works").tap();
  await expect(reviews.getByText("at least 3 reviewers")).toBeVisible();
  for (const kind of ["Stars with no text", "under 5 words", "in exchange for a review"]) {
    await expect(reviews.getByText(kind).first()).toBeVisible();
  }
  await expectNoSidewaysScrolling(page);
});

const menuOf = (page: Page) => page.getByRole("region", { name: "Menu" });
const spendOf = (page: Page) => page.getByRole("region", { name: "Typical spend" });

/** Opens Late Bar with these changes to its menu or spend. */
const openBar = (page: Page, changes: Partial<Place>) =>
  openApp(page, "/#/places/late", [{ ...LATE_BAR, ...changes }]);

test("a menu shows one nett price for each dish, and how charges were worked out", async ({ page }) => {
  await openBar(page, {});
  const mains = menuOf(page).getByRole("list", { name: "Mains" });
  // Sizes of one dish are together. A dish with only one keeps its whole name.
  await expect(mains.locator(":scope > li")).toHaveText([/^LaksaSmall\s*\$8\.00Large\s*\$11\.99$/, /^Satay \(Chicken\)\s*\$10\.00$/]);
  await expect(menuOf(page)).toContainText("Charges added");
  await expect(menuOf(page)).toContainText("Menu photo posted: August 2026");
  await expect(menuOf(page)).toContainText("last updated 21 December 2026");
  await expect(menuOf(page)).not.toContainText(/est\.|12 months|Promotions|website/);
  await expectNoSidewaysScrolling(page);
});

test("only mains are open at first, and tapping another opens it", async ({ page }) => {
  await openBar(page, {});
  await expect(menuOf(page).getByText("Satay (Chicken)")).toBeVisible();
  await expect(menuOf(page).getByText("Iced Tea")).toBeHidden();
  await menuOf(page).getByText("Drinks (1)").tap();
  await expect(menuOf(page).getByText("Iced Tea")).toBeVisible();
  await expect(menuOf(page).getByText("$3.50")).toBeVisible();
});

test("with no mains, the longest kind of dish is open", async ({ page }) => {
  const dishes = (["Side", "Dessert", "Dessert"] as const).map((type, number) => ({
    name: `${type} ${number}`,
    type,
    nett_price: 4,
    estimated: false,
    description: null,
  }));
  await openBar(page, { menu: menu({ dishes }) });
  await expect(menuOf(page).getByText("Dessert 1")).toBeVisible();
  await expect(menuOf(page).getByText("Side 0")).toBeHidden();
});

test("unclear charges show only the higher price, marked est.", async ({ page }) => {
  const dishes = [{ name: "Laksa", type: "Main" as const, nett_price: 11.99, estimated: true, description: null }];
  await openBar(page, { menu: menu({ dishes, charges: "Charges estimated" }) });
  await expect(menuOf(page).getByRole("list", { name: "Mains" })).toHaveText(/^Laksa\s*\$11\.99 est\.$/);
  await expect(menuOf(page)).toContainText("Charges estimated");
});

test("descriptions show under a dish, and once for sizes that share one", async ({ page }) => {
  const dish = (name: string, description: string | null) => ({
    name,
    description,
    type: "Main" as const,
    nett_price: 8,
    estimated: false,
  });
  const dishes = [
    dish("Laksa (Small)", "Prawns in spicy coconut broth"),
    dish("Laksa (Large)", "Prawns in spicy coconut broth"),
    dish("Tart (Classic)", "Bacon and onion"),
    dish("Tart (Veggie)", "Courgette and onion"),
    dish("Pie", null),
  ];
  await openBar(page, { menu: menu({ dishes }) });
  const mains = menuOf(page).getByRole("list", { name: "Mains" });
  await expect(mains.locator(":scope > li")).toHaveText([
    /^Laksa\s*Prawns in spicy coconut broth\s*Small\s*\$8\.00\s*Large\s*\$8\.00$/,
    /^Tart\s*Classic\s*Bacon and onion\s*\$8\.00\s*Veggie\s*Courgette and onion\s*\$8\.00$/,
    /^Pie\s*\$8\.00$/,
  ]);
  await expectNoSidewaysScrolling(page);
});

for (const [charges, says] of [
  ["Service charge added", "only service charge is extra"],
  ["GST added", "only GST is extra"],
] as const) {
  test(`a menu with "${charges}" explains it`, async ({ page }) => {
    await openBar(page, { menu: menu({ charges }) });
    await expect(menuOf(page)).toContainText(charges);
    await expect(menuOf(page)).toContainText(says);
  });
}

for (const [posted, shown, old] of [
  ["2025-12-20", "Menu photo posted: December 2025", true],
  ["2025-12-21", "Menu photo posted: December 2025", false], // exactly 12 months, in UTC
  [null, "Photo date unknown", false],
] as const) {
  test(`a menu photo posted ${posted ?? "on no known date"} is ${old ? "" : "not "}marked old`, async ({ page }) => {
    await openBar(page, { menu: menu({ photo_posted: posted }) });
    await expect(menuOf(page)).toContainText(shown);
    await expect(menuOf(page).getByText("more than 12 months old")).toHaveCount(old ? 1 : 0);
  });
}

test("a menu from a website links to it, and lists promotions apart with their months", async ({ page }) => {
  const promotions = [
    { name: "Lunch Set", nett_price: 45.56, estimated: false, description: "Soup and pasta", month: "2026-11" },
    { name: "Festive Set", nett_price: 30, estimated: true, description: null, month: null },
  ];
  const website = "https://example.com/menu";
  await openBar(page, { menu: menu({ photo_posted: null, website, promotions }) });
  await expect(menuOf(page).getByRole("link", { name: "the place’s website" })).toHaveAttribute(
    "href",
    website,
  );
  await expect(menuOf(page)).toContainText("read on 21 December 2026");
  await expect(menuOf(page)).not.toContainText(/photo/i);
  await expect(menuOf(page).getByRole("list", { name: "Promotions" }).getByRole("listitem")).toHaveText([
    /^Lunch Set\s*Soup and pasta\s*November 2026\s*\$45\.56$/,
    /^Festive Set\s*date unknown\s*\$30\.00 est\.$/,
  ]);
  await expect(menuOf(page)).toContainText("may have ended");
  await expect(menuOf(page)).toContainText("posted, or its web page last changed");
  await expectNoSidewaysScrolling(page);
});

test("no menu says so and links to Google Maps", async ({ page }) => {
  await openBar(page, { menu: menu({ dishes: [], charges: null, photo_posted: null }) });
  await expect(menuOf(page)).toContainText("No menu found");
  await expect(menuOf(page).getByRole("link", { name: "Google Maps" })).toHaveAttribute(
    "href",
    LATE_BAR.google_maps,
  );
  await expect(menuOf(page)).toContainText("last updated 21 December 2026");
  await expect(menuOf(page)).not.toContainText(/photo|charges|unknown/i);
});

test("a menu that could not be read is linked instead", async ({ page }) => {
  const website = "https://menu.example/";
  await openBar(page, { menu: menu({ dishes: [], charges: null, photo_posted: null, website }) });
  await expect(menuOf(page)).toContainText("No prices to show");
  await expect(menuOf(page).getByRole("link", { name: "See the menu online" })).toHaveAttribute(
    "href",
    website,
  );
});

test("typical spend shows one band, with its source and last update", async ({ page }) => {
  await openBar(page, {});
  await expect(spendOf(page)).toContainText("$10–20 for one person");
  await expect(spendOf(page)).toContainText("From menu");
  await expect(spendOf(page)).toContainText("last updated 20 December 2026");
  await expect(spendOf(page)).not.toContainText(/est\.|may have changed/);
});

test("typical spend says if it is an estimate or prices may have changed", async ({ page }) => {
  const source = "From menu, no drink prices";
  await openBar(page, { spend: spend({ estimated: true, may_have_changed: true, source }) });
  await expect(spendOf(page)).toContainText("$10–20 est.");
  await expect(spendOf(page)).toContainText(source);
  await expect(spendOf(page)).toContainText("Prices may have changed");
});

test("typical spend that cannot be worked out is Unknown", async ({ page }) => {
  await openBar(page, { spend: spend({ band: null, source: null }) });
  await expect(spendOf(page)).toContainText("Unknown");
  await expect(spendOf(page)).toContainText("last updated 20 December 2026");
  await expect(spendOf(page)).not.toContainText(/\$|From/);
});

test("a menu nobody has looked for is Unknown, not missing", async ({ page }) => {
  await openApp(page, "/#/places/nohours");
  await expect(menuOf(page)).toContainText("Unknown");
  await expect(spendOf(page)).toContainText("Unknown");
  await expect(menuOf(page)).not.toContainText(/No menu found|last updated/);
});

for (const [what, changes, words] of [
  ["Yes", {}, "Yes From 3 reviews, 2 photos"],
  ["No from one photo", { answer: "No", review_count: 0, photo_count: 1 }, "No From 1 photo"],
  ["Partial", { answer: "Partial", photo_count: 0 }, "Partial seats with and without aircon From 3 reviews"],
  [
    "only what is usual for the building",
    { answer: "No", review_count: 0, photo_count: 0, source: "Usual for its hawker centre" },
    "No Usual for its hawker centre",
  ],
  [
    "usual for the building, with evidence that does not overrule it",
    { review_count: 1, photo_count: 0, source: "Usual for its mall" },
    "Yes Usual for its mall. 1 review does not settle it",
  ],
  [
    "usual for the building, with evidence that disagrees",
    { source: "Usual for its mall" },
    "Yes Usual for its mall. 3 reviews, 2 photos do not settle it",
  ],
  ["Unknown", { answer: "Unknown", review_count: 0, photo_count: 0 }, "Unknown Not clear from reviews or photos"],
  ["Unknown because of a conflict", { answer: "Unknown" }, "Unknown 3 reviews, 2 photos, which disagree"],
  ["the owner's answer", { review_count: 0, photo_count: 0 }, "Yes"],
] as [string, Partial<Aircon>, string][]) {
  test(`aircon can be ${what}`, async ({ page }) => {
    await openBar(page, { aircon: aircon(changes) });
    await expect(page.getByRole("region", { name: "Aircon" })).toHaveText(
      `Aircon ${words} Aircon last updated 19 December 2026`,
      { useInnerText: true },
    );
    await expectNoSidewaysScrolling(page);
  });
}

const MAY_STILL = "It may still take them. Look for a CDC Vouchers sticker, or ask";
for (const [changes, words] of [
  [{}, "On official list List checked 18 December 2026"],
  [
    { answer: "Reviews say yes", review_count: 2 },
    "Reviews say yes From 2 reviews, the latest on 18 December 2026",
  ],
  [
    { answer: "Reviews say no", review_count: 1 },
    "Reviews say no From 1 review, the latest on 18 December 2026",
  ],
  [{ answer: "Not found on official list" }, `Not found on official list ${MAY_STILL} List checked 18 December 2026`],
  // The owner's answers
  [{ answer: "Reviews say yes", date: null }, "Reviews say yes"],
  [{ answer: "Reviews say no", review_count: 3, date: null }, "Reviews say no From 3 reviews"],
] as [Partial<Vouchers>, string][]) {
  test(`CDC vouchers can be: ${words}`, async ({ page }) => {
    await openBar(page, { cdc_vouchers: vouchers(changes) });
    const section = page.getByRole("region", { name: "CDC vouchers" });
    await expect(section).toHaveText(`CDC vouchers ${words} CDC Vouchers GoWhere`, { useInnerText: true });
    await expect(section.getByRole("link")).toHaveAttribute("href", "https://www.gowhere.gov.sg/cdcvouchers");
    await expect(section).not.toContainText(/not accepted/i);
    await expectNoSidewaysScrolling(page);
  });
}

test("aircon nobody has worked out is Unknown, with no date", async ({ page }) => {
  await openBar(page, { aircon: null });
  await expect(page.getByRole("region", { name: "Aircon" })).toHaveText("Aircon Unknown", { useInnerText: true });
});

test("CDC vouchers are Unknown if the official list was never fetched", async ({ page }) => {
  await openBar(page, { cdc_vouchers: null });
  await expect(page.getByRole("region", { name: "CDC vouchers" })).toHaveText("CDC vouchers Unknown", {
    useInnerText: true,
  });
});

const peakTimes = (changes: Partial<PeakTimes>): PeakTimes => ({
  busiest: [],
  queue_mealtimes: [],
  updated: "2026-12-18",
  ...changes,
});
const peakTimesOf = (page: Page) => page.getByRole("region", { name: "Peak times" });

test("peak times show the two busiest days, and never as live", async ({ page }) => {
  const busiest = ["Fri, lunch (11 am–1 pm, 2–3 pm) and dinner (7–9 pm)", "Sat, supper (10 pm–1 am)"];
  await openBar(page, { peak_times: peakTimes({ busiest }) });
  await expect(peakTimesOf(page).getByRole("list", { name: "Usually busiest" }).getByRole("listitem")).toHaveText(busiest);
  await expect(peakTimesOf(page)).toContainText("Peak times last updated 18 December 2026");
  await expect(peakTimesOf(page)).not.toContainText(/unknown|queues|live|now/i);
  await expectNoSidewaysScrolling(page);
});

for (const [mealtimes, words] of [
  [["Lunch"], "lunch"],
  [["Lunch", "Dinner"], "lunch and dinner"],
  [["Breakfast", "Lunch", "Supper"], "breakfast, lunch and supper"],
] as [PeakTimes["queue_mealtimes"], string][]) {
  test(`peak times can come from reviews that mention queues at ${words}`, async ({ page }) => {
    await openBar(page, { peak_times: peakTimes({ queue_mealtimes: mealtimes }) });
    await expect(peakTimesOf(page)).toHaveText(
      `Peak times Reviews mention queues at ${words} Peak times last updated 18 December 2026`,
      { useInnerText: true },
    );
  });
}

test("peak times are Unknown if nothing says when, with the date it was checked", async ({ page }) => {
  await openBar(page, { peak_times: peakTimes({}) });
  await expect(peakTimesOf(page)).toHaveText("Peak times Unknown Peak times last updated 18 December 2026", {
    useInnerText: true,
  });
});

test("peak times nobody has looked for are Unknown, with no date", async ({ page }) => {
  await openBar(page, { peak_times: null });
  await expect(peakTimesOf(page)).toHaveText("Peak times Unknown", { useInnerText: true });
});

test("the map credits OneMap, as its terms require", async ({ page }) => {
  await openApp(page);
  await expect(map(page).getByRole("link", { name: "OneMap" })).toBeVisible();
  await expect(map(page).getByRole("link", { name: "Singapore Land Authority" })).toBeVisible();
  await expect(map(page).locator('img[src*="om_logo"]')).toBeVisible();
});

test("the date night tag shows with its note, apart from the place type", async ({ page }) => {
  await openApp(page);
  const bar = list(page).filter({ hasText: "Late Bar" });
  await expect(bar.locator(".date-night")).toHaveText("Date night Based on what reviews say");
  await expect(bar.locator(".kind")).toHaveText("Bar · Teochew · Chinese");
  await expectNoSidewaysScrolling(page);
  await bar.getByRole("link").tap();
  const article = page.getByRole("article");
  await expect(article.locator(".date-night")).toHaveText("Date night Based on what reviews say");
  await expect(article.locator("dd").first()).toHaveText("Bar"); // its type
  await expectNoSidewaysScrolling(page);
});

test("a place with no date night tag says nothing about it", async ({ page }) => {
  await openApp(page, "/", [NOODLES, NO_HOURS]);
  await expect(list(page)).toHaveCount(2);
  await expect(page.locator(".places")).not.toContainText(/date night|romantic|suitable|assessed/i);
  await list(page).filter({ hasText: "日日茶" }).getByRole("link").tap();
  await expect(page.getByRole("article")).toBeVisible();
  await expect(page.getByRole("article")).not.toContainText(/date night|romantic|suitable|assessed/i);
});

test("says so if the places cannot be loaded", async ({ page }) => {
  await page.route("**/data/places.json", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText("could not be loaded");
});

test("the list still works if the map's code cannot be loaded", async ({ page }) => {
  await page.route("**/assets/PlaceMap-*.js", (route) => route.abort());
  await openApp(page);
  await expect(map(page)).toContainText("The map could not be loaded");
  await expect(list(page)).toHaveCount(3);
});

/** Answers this app's own server function, or fails if nothing is given, as when OneMap is down. */
async function answerWith(page: Page, answers: { places?: object[]; stations?: object[] }): Promise<object[]> {
  const asked: object[] = [];
  await page.route("**/api/start", (route) => {
    const question = route.request().postDataJSON();
    asked.push(question);
    const json = "search" in question ? answers.places && { places: answers.places } : answers.stations && { stations: answers.stations };
    return json ? route.fulfill({ json }) : route.fulfill({ status: 502, json: { error: "OneMap did not answer." } });
  });
  return asked;
}

const BEDOK_HOME = { name: "1 Bedok Road Singapore 469000", lat: 1.33, lon: 103.92 };
const TO_BEDOK = [{ name: "Bedok", minutes: 7, by: "public transport" }];
// Late Bar is by Telok Ayer (3 minutes) or Raffles Place (6), and Far Cafe by Bedok.
const FAR_CAFE = place("far", "Far Cafe", {
  lat: 1.3245,
  lon: 103.93,
  nearest_stations: [{ name: "Bedok", walking_minutes: 2 }],
});
const travelOf = (page: Page, name: string) => list(page).filter({ hasText: name }).locator(".travel");
const box = (page: Page) => page.getByRole("dialog");

async function openBox(page: Page, typed?: string): Promise<void> {
  await page.getByRole("button", { name: /^From/ }).tap();
  if (typed) await box(page).getByLabel("Station, address or postal code").fill(typed);
}

test("opens with travel times from Raffles Place, the nearest place first", async ({ page }) => {
  const asked = await answerWith(page, {});
  await openApp(page, "/", [FAR_CAFE, LATE_BAR]);
  await expect(page.getByRole("banner")).toContainText("Places to eat in the CBD");
  const from = page.getByRole("button", { name: "From Raffles Place" });
  await expect(from).toBeVisible();
  await page.addStyleTag({ content: "* { font-family: Verdana, 'DejaVu Sans' !important }" }); // wide ones
  const cutOff = await from.locator("span").first().evaluate((one) => one.scrollWidth > one.clientWidth);
  expect(cutOff).toBe(false); // both fit beside each other on a phone
  await expect(list(page).first()).toContainText("Late Bar");
  await expect(travelOf(page, "Late Bar")).toHaveText("6 min · walk");
  await expect(travelOf(page, "Far Cafe")).toHaveText(/^\d+ min · Raffles Place → Bedok, then 2 min walk$/);
  expect(asked).toEqual([]); // so it opens even if OneMap is down
});

test("a station can be chosen while typing, with no question to OneMap", async ({ page }) => {
  const asked = await answerWith(page, {});
  await openApp(page, "/", [LATE_BAR, FAR_CAFE]);
  await openBox(page, "bedok mrt");
  await expect(box(page).getByRole("listitem")).toHaveText(["Bedok station", "Bedok North station", "Bedok Reservoir station"]);
  await expectNoSidewaysScrolling(page);
  await box(page).getByRole("button", { name: "Bedok station" }).tap();
  await expect(box(page)).toBeHidden();
  await expect(page.getByRole("button", { name: "From Bedok" })).toBeVisible();
  await expect(list(page).first()).toContainText("Far Cafe");
  await expect(travelOf(page, "Far Cafe")).toHaveText("2 min · walk");
  await expect(travelOf(page, "Late Bar")).toHaveText(/^\d+ min · Bedok → (Telok Ayer|Raffles Place), then \d min walk$/);
  expect(asked).toEqual([]);
});

test("an address or postal code can be typed, with the way to the first station shown", async ({ page }) => {
  const asked = await answerWith(page, { places: [BEDOK_HOME], stations: TO_BEDOK });
  await openApp(page, "/", [LATE_BAR]);
  await openBox(page, "469000");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: `From ${BEDOK_HOME.name}` })).toBeVisible();
  await expect(travelOf(page, "Late Bar")).toContainText("7 min by public transport to Bedok → ");
  await expect(travelOf(page, "Late Bar")).not.toContainText("rough");
  expect(asked).toEqual([{ search: "469000" }, { lat: 1.33, lon: 103.92 }]);
  await expectNoSidewaysScrolling(page);
});

test("several addresses can be chosen from", async ({ page }) => {
  const places = [{ ...BEDOK_HOME, name: "1 Other Road" }, BEDOK_HOME];
  await answerWith(page, { places, stations: TO_BEDOK });
  await openApp(page);
  await openBox(page, "Bedok Road");
  await box(page).getByRole("button", { name: "Search" }).tap();
  await box(page).getByRole("button", { name: BEDOK_HOME.name }).tap();
  await expect(page.getByRole("button", { name: `From ${BEDOK_HOME.name}` })).toBeVisible();
});

test("the device's location can be used", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 1.33, longitude: 103.92 });
  const asked = await answerWith(page, { stations: TO_BEDOK });
  await openApp(page, "/", [LATE_BAR]);
  await openBox(page);
  await box(page).getByRole("button", { name: "Use my location" }).tap();
  await expect(page.getByRole("button", { name: "From your location" })).toBeVisible();
  await expect(travelOf(page, "Late Bar")).toContainText("to Bedok → ");
  expect(asked).toEqual([{ lat: 1.33, lon: 103.92 }]);
});

test("a location that cannot be used says what to do instead", async ({ page }) => {
  await page.addInitScript(() => {
    navigator.geolocation.getCurrentPosition = (_, failed) => failed?.({} as GeolocationPositionError);
  });
  await openApp(page);
  await openBox(page);
  await box(page).getByRole("button", { name: "Use my location" }).tap();
  await expect(box(page).getByRole("status")).toContainText("Your location is not available");
});

test("a location outside Singapore says so, and keeps the old start", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 51.5, longitude: -0.1 });
  await page.route("**/api/start", (route) => route.fulfill({ status: 400, json: { error: "" } }));
  await openApp(page);
  await openBox(page);
  await box(page).getByRole("button", { name: "Use my location" }).tap();
  await expect(box(page).getByRole("status")).toContainText("outside Singapore");
  await box(page).getByRole("button", { name: "Cancel" }).tap();
  await expect(page.getByRole("button", { name: "From Raffles Place" })).toBeVisible();
});

test("a station typed in full works with Enter, even if OneMap is down", async ({ page }) => {
  const asked = await answerWith(page, {});
  await openApp(page);
  await openBox(page, "Bedok MRT");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "From Bedok" })).toBeVisible();
  expect(asked).toEqual([]);
});

test("if OneMap cannot time the way to a station, times are marked as rough estimates", async ({ page }) => {
  await answerWith(page, { places: [BEDOK_HOME] });
  await openApp(page, "/", [LATE_BAR]);
  await openBox(page, "1 Bedok Road");
  await page.keyboard.press("Enter");
  await expect(travelOf(page, "Late Bar")).toHaveText(/^\d+ min \(rough estimate\) · \d+ min walk to /);
  await list(page).getByRole("link").first().tap();
  await expect(page.getByRole("article")).toContainText("rough estimate");
});

test("if addresses cannot be searched, the box says so and stations still work", async ({ page }) => {
  await answerWith(page, {});
  await openApp(page);
  await openBox(page, "1 Bedok Road");
  await page.keyboard.press("Enter");
  const message = box(page).getByRole("status");
  await expect(message).toContainText("Address search is not working");
  await expect(message).toHaveCSS("color", "rgb(20, 33, 61)"); // dark on white, not the header's pale text
  await expectNoSidewaysScrolling(page);
  expect(await box(page).evaluate((one) => one.scrollWidth > one.clientWidth)).toBe(false);
  await box(page).getByRole("searchbox").fill("bugis");
  await box(page).getByRole("button", { name: "Bugis station" }).tap();
  await expect(page.getByRole("button", { name: "From Bugis" })).toBeVisible();
});

test("a search that finds nothing says so", async ({ page }) => {
  await answerWith(page, { places: [] });
  await openApp(page);
  await openBox(page, "zzzz");
  await page.keyboard.press("Enter");
  await expect(box(page).getByRole("status")).toContainText("No address found");
});

test("a start chosen after closing the box is not replaced by a slow answer", async ({ page }) => {
  let release = () => {};
  const slow = new Promise<void>((resolve) => (release = resolve));
  await openApp(page);
  await page.route("**/api/start", async (route) => {
    await slow;
    await route.fulfill({ json: { places: [BEDOK_HOME] } }).catch(() => {}); // it was cancelled
  });
  await openBox(page, "469000");
  await page.keyboard.press("Enter");
  await expect(box(page).getByRole("status")).toContainText("Searching");
  await box(page).getByRole("button", { name: "Cancel" }).tap();
  release();
  await openBox(page, "bugis");
  await box(page).getByRole("button", { name: "Bugis station" }).tap();
  await expect(page.getByRole("button", { name: "From Bugis" })).toBeVisible();
});

test("a place shows its travel time, nearest station and directions", async ({ page }) => {
  await openApp(page, "/#/places/far", [FAR_CAFE]);
  const article = page.getByRole("article");
  await expect(article).toContainText(/\d+ min from Raffles Place/);
  await expect(article).toContainText("Raffles Place → Bedok, then 2 min walk");
  await expect(article).toContainText(/Nearest MRT\s*Bedok, 2 min walk/);
  const link = await article.getByRole("link", { name: "Directions in Google Maps" }).getAttribute("href");
  const url = new URL(link!);
  expect(url.origin + url.pathname).toBe("https://www.google.com/maps/dir/");
  expect(Object.fromEntries(url.searchParams)).toMatchObject({
    api: "1", origin: "1.28413,103.85146", destination_place_id: "far", travelmode: "transit",
  });
});

// Late Bar is open, rated and has a menu. Test Noodles is closed and has too few reviews. Nothing is
// known about Mystery Cafe but its type.
const MYSTERY = place("mystery", "Mystery Cafe", { place_type: "Cafe", lat: 1.2766 });
const SAMPLES = [LATE_BAR, NOODLES, MYSTERY];

const filters = (page: Page) => page.getByRole("dialog", { name: "Filters" });
const openFilters = (page: Page) => page.getByRole("button", { name: /^Filters/ }).tap();
const names = (page: Page) => list(page).locator(".name");
const search = (page: Page) => page.getByRole("searchbox", { name: "Search for a place or dish" });

test("filters combine, count as they change, and apply to the list and the map", async ({ page }) => {
  await openApp(page, "/", SAMPLES);
  await openFilters(page);
  const status = filters(page).getByRole("status");
  await expect(status).toHaveText("3 places");
  await filters(page).getByRole("checkbox", { name: "Bar" }).tap();
  await expect(status).toHaveText("1 place");
  await filters(page).getByRole("checkbox", { name: "Hawker" }).tap();
  await expect(status).toHaveText("2 places");
  await filters(page).getByLabel("Lowest Reviews+").selectOption("4.0 or more");
  await expect(status).toContainText("1 place");
  await expect(status).toContainText("1 more is hidden");
  await expectNoSidewaysScrolling(page);
  await filters(page).getByRole("button", { name: "Done" }).tap();

  await expect(page.getByRole("heading", { name: "1 place", exact: true })).toBeVisible();
  await expect(page.getByRole("main")).toContainText("1 more is hidden");
  await expect(names(page)).toHaveText(["Late Bar"]);
  await expect(map(page).getByRole("link", { name: "Late Bar" })).toBeVisible();
  await expect(map(page).locator(".pin")).toHaveCount(1);
  await expect(page.getByRole("button", { name: "Filters (2)" })).toBeVisible();
  await expectNoSidewaysScrolling(page);

  // They are kept while a place is opened, until they are cleared.
  await list(page).getByRole("link").tap();
  await page.getByRole("link", { name: "Back" }).tap();
  await expect(names(page)).toHaveText(["Late Bar"]);
  await openFilters(page);
  await filters(page).getByRole("button", { name: "Clear filters" }).tap();
  await expect(status).toHaveText("3 places");
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await expect(list(page)).toHaveCount(3);
  await expect(page.getByRole("button", { name: "Filters", exact: true })).toBeVisible();
});

for (const [label, option] of [
  ["Highest typical spend", "Under $20"],
  ["Longest travel time", "10 min"],
] as const) {
  test(`${label.toLowerCase()} can be chosen`, async ({ page }) => {
    const dear = place("dear", "Dear Diner", {
      spend: spend({ band: "$20–30" }),
      nearest_stations: [{ name: "Raffles Place", walking_minutes: 11 }],
    });
    await openApp(page, "/", [LATE_BAR, dear]);
    await openFilters(page);
    await filters(page).getByLabel(label).selectOption(option);
    await filters(page).getByRole("button", { name: "Done" }).tap();
    await expect(names(page)).toHaveText(["Late Bar"]);
  });
}

test("cuisines to choose from are in order, and several can be chosen", async ({ page }) => {
  const swiss = place("swiss", "Swiss Chalet", { cuisines: ["Swiss"] });
  const teochew = place("teochew", "Porridge", { cuisines: ["Teochew", "Chinese"] });
  await openApp(page, "/", [LATE_BAR, NOODLES, swiss, teochew]);
  await openFilters(page);
  const cuisines = filters(page).getByRole("group", { name: "Cuisine" });
  await expect(cuisines.locator("label")).toHaveText([
    "Coffee", "Matcha", "Desserts", "Drinks (alcohol)", "Chinese", "Teochew", "Swiss",
  ]);
  await cuisines.getByRole("checkbox", { name: "Drinks (alcohol)" }).tap();
  await cuisines.getByRole("checkbox", { name: "Swiss" }).tap();
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await expect(names(page)).toHaveText(["Late Bar", "Swiss Chalet"]);
});

test("aircon can be chosen, with other filters, and unknown ones are counted", async ({ page }) => {
  const partial = place("partial", "Terrace Cafe", { place_type: "Cafe", aircon: aircon({ answer: "Partial" }) });
  await openApp(page, "/", [...SAMPLES, partial]);
  await openFilters(page);
  const choices = filters(page).getByRole("group", { name: "Aircon" });
  await expect(choices.locator("label")).toHaveText(["Yes", "No"]);
  await choices.getByRole("checkbox", { name: "Yes" }).tap();
  const status = filters(page).getByRole("status");
  await expect(status).toContainText("2 places"); // one is Partial
  await expect(status).toContainText("1 more is hidden"); // Mystery Cafe
  await filters(page).getByRole("checkbox", { name: "Cafe" }).tap();
  await expect(status).toContainText("1 place");
  await expectNoSidewaysScrolling(page);
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await expect(names(page)).toHaveText(["Terrace Cafe"]);
  await expect(page.getByRole("button", { name: "Filters (2)" })).toBeVisible();
});

test("filtering by CDC vouchers says why each place is there", async ({ page }) => {
  const reviewed = place("reviewed", "Kopi Corner", {
    cdc_vouchers: vouchers({ answer: "Reviews say yes", review_count: 1 }),
  });
  const missing = place("missing", "Missing Cafe", {
    cdc_vouchers: vouchers({ answer: "Not found on official list" }),
  });
  await openApp(page, "/", [LATE_BAR, reviewed, missing]);
  await expect(list(page).first()).not.toContainText("CDC");
  await openFilters(page);
  await filters(page).getByRole("checkbox", { name: "CDC vouchers" }).tap();
  await expect(filters(page).getByRole("status")).toContainText("1 more is hidden");
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await expect(list(page).filter({ hasText: "Late Bar" })).toContainText("CDC vouchers: On official list");
  await expect(list(page).filter({ hasText: "Kopi Corner" })).toContainText("CDC vouchers: Reviews say yes");
  await expect(names(page)).toHaveCount(2);
  await expect(page.getByRole("button", { name: "Filters (1)" })).toBeVisible();
  await expectNoSidewaysScrolling(page);
});

test("open now follows the time, and the open place keeps its pin", async ({ page }) => {
  await openApp(page, "/", SAMPLES);
  await openFilters(page);
  await filters(page).getByRole("checkbox", { name: "Open now" }).tap();
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await expect(names(page)).toHaveText(["Late Bar"]);
  await expect(page.getByRole("main")).toContainText("1 more is hidden"); // Mystery Cafe
  await list(page).getByRole("link").tap();
  await page.clock.fastForward("01:01:00"); // past its closing time, 2 am
  await expect(page.getByRole("article")).toContainText("Closed");
  await expect(map(page).getByRole("link", { name: "Late Bar" })).toBeVisible();
  await page.getByRole("link", { name: "Back" }).tap();
  await expect(page.getByRole("heading", { name: "0 places" })).toBeVisible();
  await expect(map(page).locator(".pin")).toHaveCount(0);
});

test("search finds places by name or dish, and can be cleared", async ({ page }) => {
  await openApp(page, "/", SAMPLES);
  await search(page).fill("satay");
  await expect(names(page)).toHaveText(["Late Bar"]);
  await expect(map(page).locator(".pin")).toHaveCount(1);
  await search(page).fill("nood");
  await expect(names(page)).toHaveText(["Test Noodles"]);
  await search(page).fill("pizza");
  await expect(page.getByRole("heading", { name: "0 places" })).toBeVisible();
  await expect(map(page).locator(".pin")).toHaveCount(0);
  await expectNoSidewaysScrolling(page);
  await page.getByRole("button", { name: "Clear search and filters" }).tap();
  await expect(list(page)).toHaveCount(3);
  await expect(search(page)).toHaveValue("");
});

test("places can be sorted by rating or price, which the list shows", async ({ page }) => {
  const best = place("best", "Best Bistro", {
    reviews_plus: reviewsPlus({ rating: 4.8 }),
    spend: spend({ band: "$100+", estimated: true }),
    nearest_stations: [{ name: "Raffles Place", walking_minutes: 30 }],
  });
  await openApp(page, "/", [NOODLES, best, LATE_BAR]);
  await expect(list(page).filter({ hasText: "Best Bistro" })).toContainText("Reviews+ 4.8 · Spend $100+ est.");
  await expect(list(page).filter({ hasText: "Test Noodles" })).toContainText(
    "Reviews+ not enough data · Spend unknown",
  );
  await page.getByLabel("Sort by").selectOption("Rating");
  await expect(names(page)).toHaveText(["Best Bistro", "Late Bar", "Test Noodles"]);
  await page.getByLabel("Sort by").selectOption("Price");
  await expect(names(page)).toHaveText(["Late Bar", "Best Bistro", "Test Noodles"]);
  await page.getByLabel("Sort by").selectOption("Travel time");
  await expect(names(page).last()).toHaveText("Best Bistro");
  await expectNoSidewaysScrolling(page);
});

test("sorting keeps a tapped group, and a new search ends it", async ({ page }) => {
  await openApp(page, "/", SAMPLES);
  await map(page).getByRole("button", { name: "2 places here" }).tap();
  await expect(list(page)).toHaveCount(2);
  await page.getByLabel("Sort by").selectOption("Rating");
  await expect(page.getByRole("heading", { name: "2 places here" })).toBeVisible();
  await expect(map(page).getByRole("button", { name: "2 places here" })).toHaveAttribute("aria-pressed", "true");
  await search(page).fill("late");
  await expect(names(page)).toHaveText(["Late Bar"]);
  await search(page).fill("");
  await expect(list(page)).toHaveCount(3);
});

test("the search, sort and filters are big enough for a thumb", async ({ page }) => {
  await openApp(page);
  const tooSmall = () =>
    page.evaluate(() =>
      [...document.querySelectorAll(".find > *, .count select, dialog[open] :is(label, select, button)")]
        .filter((element) => element.checkVisibility() && element.getBoundingClientRect().height < 44)
        .map((element) => element.outerHTML),
    );
  expect(await tooSmall()).toEqual([]);
  await openFilters(page);
  expect(await tooSmall()).toEqual([]);
});

test("going back to a place while the filters are open closes them", async ({ page }) => {
  await openApp(page, "/", SAMPLES);
  await list(page).getByRole("link", { name: "Late Bar" }).tap();
  await page.getByRole("link", { name: "Back" }).tap();
  await openFilters(page);
  await page.goBack();
  await expect(page.getByRole("article")).toBeVisible();
  await page.getByRole("link", { name: "Back" }).tap(); // an open box would block this
  await expect(list(page)).toHaveCount(3);
});

test("a tapped group stays when a place elsewhere closes", async ({ page }) => {
  const always = Object.fromEntries(DAYS.map((day) => [day, [["00:00", "24:00"]]])) as unknown as Hours;
  await openApp(page, "/", [LATE_BAR, { ...NOODLES, hours: always }, { ...MYSTERY, hours: always }]);
  await openFilters(page);
  await filters(page).getByRole("checkbox", { name: "Open now" }).tap();
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await map(page).getByRole("button", { name: "2 places here" }).tap();
  await expect(map(page).getByRole("link", { name: "Late Bar" })).toBeVisible();
  await page.clock.fastForward("01:01:00");
  await expect(map(page).getByRole("link", { name: "Late Bar" })).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "2 places here" })).toBeVisible();
});

test("date night can be chosen, with other filters, and hides nothing as unknown", async ({ page }) => {
  const bistro = place("bistro", "Candle Bistro", { date_night: true });
  await openApp(page, "/", [...SAMPLES, bistro]);
  await openFilters(page);
  await filters(page).getByRole("checkbox", { name: "Date night" }).tap();
  const status = filters(page).getByRole("status");
  await expect(status).toHaveText("2 places"); // and nothing about hidden ones
  await filters(page).getByRole("checkbox", { name: "Bar" }).tap();
  await expect(status).toHaveText("1 place");
  await expectNoSidewaysScrolling(page);
  await filters(page).getByRole("button", { name: "Done" }).tap();
  await expect(names(page)).toHaveText(["Late Bar"]);
  await expect(page.getByRole("main")).not.toContainText("hidden");
  await expect(page.getByRole("button", { name: "Filters (2)" })).toBeVisible();
});

const reportLink = (page: Page) => page.getByRole("button", { name: "Report an error" });
const reportText = (page: Page) => box(page).getByLabel("What is wrong, and what is right?");

/** Stands in for this app's own server function, so nothing reaches GitHub. */
async function answerReports(page: Page, answer: Parameters<Route["fulfill"]>[0] | "no answer"): Promise<object[]> {
  const reports: object[] = [];
  await page.route("**/api/report", (route) => {
    reports.push(route.request().postDataJSON());
    return answer === "no answer" ? route.abort() : route.fulfill(answer);
  });
  return reports;
}

test("every place has a link to report an error, which sends the place's ID and the text", async ({ page }) => {
  const reports = await answerReports(page, { json: { sent: true } });
  await openApp(page);
  for (const { id, name } of PLACES) {
    await page.goto(`/#/places/${id}`);
    await reportLink(page).tap();
    await expect(box(page)).toHaveAccessibleName(`Report an error about ${name}`);
    await expect(box(page)).toContainText("Leave out names, contact details and anything else personal.");
    await reportText(page).fill("The laksa is $9 now.");
    await box(page).getByRole("button", { name: "Send" }).tap();
    await expect(box(page).getByRole("status")).toHaveText("Thank you. Your report was sent.");
    await expect(reportText(page)).toBeHidden();
    const close = box(page).getByRole("button", { name: "Close" });
    await expect(close).toBeFocused();
    await close.tap();
    await expect(box(page)).toBeHidden();
    expect(reports.pop()).toEqual({ place: id, text: "The laksa is $9 now." });
  }
  await reportLink(page).tap(); // to report something else
  await expect(reportText(page)).toHaveValue("");
  await expect(box(page).getByRole("status")).toHaveText("");
});

for (const [what, answer, words] of [
  ["reports are not set up", { status: 503, json: { error: "" } }, "Reports are not set up yet, so yours was not sent."],
  ["there are too many", { status: 429, json: { error: "" } }, "Too many reports were sent recently, so yours was not."],
  ["GitHub refuses it", { status: 502, json: { error: "GITHUB-SAYS" } }, "your report may not have been sent."],
  ["the answer is the app's page", { body: "<!doctype html>", contentType: "text/html" }, "your report may not have been sent."],
  ["the answer does not say it was sent", { json: {} }, "your report may not have been sent."],
  ["there is no answer", "no answer", "your report may not have been sent."],
] as const) {
  test(`if ${what}, a report is kept and never called sent`, async ({ page }) => {
    const reports = await answerReports(page, answer);
    await openApp(page, "/#/places/late");
    await reportLink(page).tap();
    await reportText(page).fill("It has closed.");
    await box(page).getByRole("button", { name: "Send" }).tap();
    const status = box(page).getByRole("status");
    await expect(status).toContainText(words);
    await expect(status).toContainText("What you typed is still here.");
    await expect(box(page)).not.toContainText(/Your report was sent|GITHUB-SAYS/);
    await expect(reportText(page)).toHaveValue("It has closed.");
    await expectNoSidewaysScrolling(page);
    await box(page).getByRole("button", { name: "Send" }).tap(); // it can be tried again
    await expect.poll(() => reports.length).toBe(2);
  });
}

test("a report is not sent while offline, and can be once connected", async ({ page, context }) => {
  const reports = await answerReports(page, { json: { sent: true } });
  await openApp(page, "/#/places/late");
  await reportLink(page).tap();
  await reportText(page).fill("It has closed.");
  await context.setOffline(true);
  await box(page).getByRole("button", { name: "Send" }).tap();
  await expect(box(page).getByRole("status")).toContainText("You are offline, so your report was not sent.");
  await expect(reportText(page)).toHaveValue("It has closed.");
  expect(reports).toEqual([]);
  await context.setOffline(false);
  await box(page).getByRole("button", { name: "Send" }).tap();
  await expect(box(page).getByRole("status")).toHaveText("Thank you. Your report was sent.");
});

test("a report being sent says so, and is sent once", async ({ page }) => {
  let reports = 0;
  let finish = () => {};
  const finished = new Promise<void>((resolve) => (finish = resolve));
  await page.route("**/api/report", async (route) => {
    reports += 1;
    await finished;
    await route.fulfill({ json: { sent: true } });
  });
  await openApp(page, "/#/places/late");
  await reportLink(page).tap();
  await reportText(page).fill("It has closed.");
  const send = box(page).getByRole("button", { name: "Send" });
  await send.tap();
  await expect(box(page).getByRole("status")).toHaveText("Sending…");
  await send.dispatchEvent("click");
  await box(page).getByRole("button", { name: "Close" }).tap(); // its answer shows on coming back
  finish();
  await reportLink(page).tap();
  await expect(box(page).getByRole("status")).toHaveText("Thank you. Your report was sent.");
  expect(reports).toBe(1);
});

test("a report can be written with a keyboard, and is kept if the box closes", async ({ page }) => {
  const reports = await answerReports(page, { json: { sent: true } });
  await openApp(page, "/#/places/late");
  await reportLink(page).focus();
  await page.keyboard.press("Enter");
  await expect(reportText(page)).toBeFocused();
  await expect(reportText(page)).toHaveAccessibleDescription(/Leave out names/);
  await box(page).getByRole("button", { name: "Send" }).press("Enter");
  await expect(box(page).getByRole("status")).toHaveText("Type what is wrong first.");
  await expect(reportText(page)).toBeFocused();
  await page.keyboard.type("Wrong hours");
  await page.keyboard.press("Escape");
  await expect(box(page)).toBeHidden();
  await expect(reportLink(page)).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(reportText(page)).toHaveValue("Wrong hours");
  await expect(box(page).getByRole("status")).toHaveText("");
  await box(page).getByRole("button", { name: "Send" }).press("Enter");
  await expect(box(page).getByRole("status")).toHaveText("Thank you. Your report was sent.");
  expect(reports).toEqual([{ place: "late", text: "Wrong hours" }]);
});

test("the report form is big enough for a thumb, and fits a long name", async ({ page }) => {
  await openApp(page, "/#/places/nohours");
  await expectNoSidewaysScrolling(page);
  await reportLink(page).tap();
  await expectNoSidewaysScrolling(page);
  expect(await box(page).evaluate((dialog) => dialog.scrollWidth - dialog.clientWidth)).toBe(0);
  const small = await page.evaluate(() =>
    [...document.querySelectorAll(".report, dialog[open] :is(textarea, button)")]
      .filter((element) => element.getBoundingClientRect().height < 44)
      .map((element) => element.outerHTML),
  );
  expect(small).toEqual([]);
});

test("the files for AI agents are served as themselves, not as the app's page", async ({ request }) => {
  const guide = await request.get("/llms.txt");
  expect(guide.headers()["content-type"]).toContain("text/plain");
  expect(await guide.text()).toMatch(/^# Nett Worth\n/);
  const schema = await request.get("/data/schema.json");
  expect(schema.headers()["content-type"]).toContain("application/json");
  expect((await schema.json()).title).toBe("Nett Worth places");
  const data = await request.get("/data/places.json");
  expect(data.headers()["content-type"]).toContain("application/json");
  expect((await data.json()).places.length).toBeGreaterThan(0);
});
