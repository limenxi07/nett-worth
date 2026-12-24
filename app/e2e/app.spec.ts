import { expect, type Page, test } from "@playwright/test";
import { DAYS, type Hours, type Place, type ReviewsPlus } from "../src/places";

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

const place = (id: string, name: string, changes: Partial<Place>): Place => ({
  id,
  name,
  place_type: "Restaurant",
  cuisines: null,
  categories: [],
  address: "1 Test St, #01-02, Singapore 069111",
  unit_number: "#01-02",
  lat: 1.28,
  lon: 103.846,
  google_maps: `https://www.google.com/maps/search/?api=1&query=Test&query_place_id=${id}`,
  hours: null,
  basics_updated: "2026-12-23",
  reviews_plus: null,
  ...changes,
});

const LATE_BAR = place("late", "Late Bar", {
  place_type: "Bar",
  cuisines: ["Teochew", "Chinese"],
  categories: ["Coffee", "Drinks"],
  hours: closedExcept({ monday: [["18:00", "02:00"]] }),
  reviews_plus: reviewsPlus({}),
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
  await expect(list(page).filter({ hasText: "Test Noodles" })).toContainText("Cuisine unknown");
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
  await expect(details).toContainText("CuisineUnknown");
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

test("the map credits OneMap, as its terms require", async ({ page }) => {
  await openApp(page);
  await expect(map(page).getByRole("link", { name: "OneMap" })).toBeVisible();
  await expect(map(page).getByRole("link", { name: "Singapore Land Authority" })).toBeVisible();
  await expect(map(page).locator('img[src*="om_logo"]')).toBeVisible();
});

test("details from later slices are left out", async ({ page }) => {
  await openApp(page, "/#/places/late");
  await expect(page.getByRole("article")).toBeVisible();
  await expect(page.locator("body")).not.toContainText(/aircon|voucher|menu|MRT|date night/i);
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
