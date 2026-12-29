import { expect, test } from "vitest";
import { cuisineChoices, EVERYTHING, findPlaces, type Query } from "./find";
import type { Aircon, Hours, Menu, Place, ReviewsPlus, Spend, Vouchers } from "./places";
import type { Journey } from "./travel";

const NOW = new Date("2026-12-21T12:00:00+08:00"); // a Monday

type Sample = Partial<Place> & { minutes?: number };

/** Finds places from samples named by their keys, and gives back the names. */
function find(samples: Record<string, Sample>, query: Partial<Query>) {
  const places = Object.entries(samples).map(([name, sample]) => place(name, sample));
  const journeys = new Map(
    Object.entries(samples).map(([name, { minutes = 10 }]): [string, Journey] => [
      name,
      { minutes, rough: false, walkOnly: false, route: "" },
    ]),
  );
  const found = findPlaces(places, journeys, { ...EVERYTHING, ...query }, NOW);
  return { names: found.places.map(({ name }) => name), unknown: found.unknown };
}

const place = (name: string, { minutes: _, ...changes }: Sample = {}): Place => ({
  id: name,
  name,
  place_type: "Restaurant",
  cuisines: null,
  categories: [],
  date_night: null,
  address: "",
  unit_number: null,
  lat: 1.28,
  lon: 103.846,
  google_maps: "",
  nearest_stations: null,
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

const rated = (rating: number | null, counted = 50, dishes: Partial<ReviewsPlus> = {}): Sample => ({
  reviews_plus: {
    rating,
    counted,
    oldest: null,
    newest: null,
    freebies_for_reviews: false,
    order_this: null,
    maybe_skip: null,
    updated: "2026-12-22",
    ...dishes,
  },
});

const costs = (band: string | null): Sample => ({
  spend: { band, estimated: false, source: null, may_have_changed: false, updated: "2026-12-22" } satisfies Spend,
});

const cooled = (answer: Aircon["answer"]): Sample => ({
  aircon: { answer, review_count: 1, photo_count: 0, source: null, updated: "2026-12-24" },
});

const vouchers = (answer: Vouchers["answer"]): Sample => ({
  cdc_vouchers: { answer, review_count: 0, date: "2026-12-24" },
});

const monday = (...times: Hours["monday"]): Sample => ({
  hours: { monday: times, tuesday: [], wednesday: [], thursday: [], friday: [], saturday: [], sunday: [] },
});

const serves = (dishes: string[], promotions: string[] = []): Sample => {
  const priced = { nett_price: 5, estimated: false, description: null };
  return {
    menu: {
      dishes: dishes.map((name) => ({ name, type: "Main", ...priced })),
      promotions: promotions.map((name) => ({ name, month: null, ...priced })),
      charges: null,
      photo_posted: null,
      website: null,
      updated: "2026-12-22",
    } satisfies Menu,
  };
};

test("with no filters every place is found, the nearest first", () => {
  expect(find({ far: { minutes: 20 }, near: { minutes: 5 } }, {})).toEqual({ names: ["near", "far"], unknown: 0 });
});

test("rating sorts the highest first, then by the most counted reviews, with no rating last", () => {
  const samples = {
    unread: { minutes: 1 },
    tooFew: { ...rated(null, 19), minutes: 1 },
    fewer: { ...rated(4.5, 21), minutes: 1 },
    best: { ...rated(4.8, 30), minutes: 30 },
    more: { ...rated(4.5, 50), minutes: 30 },
  };
  const { names } = find(samples, { sort: "rating" });
  expect(names.slice(0, 3)).toEqual(["best", "more", "fewer"]);
  expect(names.slice(3).sort()).toEqual(["tooFew", "unread"]);
});

test("price sorts by band, not as text, then by travel time, with no band last", () => {
  const samples = {
    unread: { minutes: 1 },
    noBand: { ...costs(null), minutes: 2 },
    dearest: { ...costs("$100+"), minutes: 1 },
    dear: { ...costs("$90–100"), minutes: 1 },
    farTen: { ...costs("$10–20"), minutes: 30 },
    nearTen: { ...costs("$10–20"), minutes: 3 },
    cheap: { ...costs("Under $10"), minutes: 40 },
  };
  expect(find(samples, { sort: "price" }).names).toEqual([
    "cheap", "nearTen", "farTen", "dear", "dearest", "unread", "noBand",
  ]);
});

test("a place with any of the chosen cuisines or categories is found", () => {
  const samples = {
    teochew: { cuisines: ["Teochew", "Chinese"] },
    swiss: { cuisines: ["Swiss"] },
    coffee: { cuisines: ["Swiss"], categories: ["Coffee"] } satisfies Sample,
    malay: { cuisines: ["Malay"] },
  };
  expect(find(samples, { cuisines: ["Chinese", "Malay"] }).names).toEqual(["teochew", "malay"]);
  expect(find(samples, { cuisines: ["Coffee", "Malay"] }).names).toEqual(["coffee", "malay"]);
});

test("an unknown cuisine matters only if a cuisine is chosen, because categories are always known", () => {
  const samples = { unknown: {}, matcha: { categories: ["Matcha"] } satisfies Sample };
  expect(find(samples, { cuisines: ["Swiss"] })).toEqual({ names: [], unknown: 2 });
  expect(find(samples, { cuisines: ["Matcha"] })).toEqual({ names: ["matcha"], unknown: 0 });
  expect(find(samples, { cuisines: ["Matcha", "Swiss"] })).toEqual({ names: ["matcha"], unknown: 1 });
});

test("a place of any of the chosen types is found", () => {
  const samples = {
    stall: { place_type: "Hawker" },
    bar: { place_type: "Bar" },
    cafe: { place_type: "Cafe" },
  } satisfies Record<string, Sample>;
  expect(find(samples, { placeTypes: ["Hawker", "Cafe"] })).toEqual({ names: ["stall", "cafe"], unknown: 0 });
});

test("spending under an amount includes only the bands below it", () => {
  const samples = {
    under10: costs("Under $10"),
    tens: costs("$10–20"),
    twenties: costs("$20–30"), // a figure of exactly $20 is here
    nineties: costs("$90–100"),
    hundreds: costs("$100+"),
    noBand: costs(null),
    unread: {},
  };
  expect(find(samples, { spendUnder: 10 })).toEqual({ names: ["under10"], unknown: 2 });
  expect(find(samples, { spendUnder: 20 })).toEqual({ names: ["under10", "tens"], unknown: 2 });
  expect(find(samples, { spendUnder: 100 }).names).toEqual(["under10", "tens", "twenties", "nineties"]);
});

test("the longest travel time is included", () => {
  const samples = { ten: { minutes: 10 }, eleven: { minutes: 11 } };
  expect(find(samples, { maxMinutes: 10 })).toEqual({ names: ["ten"], unknown: 0 });
});

test("the lowest rating is included, and Not enough data is unknown", () => {
  const samples = { four: rated(4), below: rated(3.9), tooFew: rated(null, 19), unread: {} };
  expect(find(samples, { minRating: 4 })).toEqual({ names: ["four"], unknown: 2 });
});

test("open now leaves out closed places, and those with unknown hours", () => {
  const samples = {
    open: monday(["11:00", "15:00"]),
    closed: monday(["17:00", "22:00"]),
    unknown: {},
  };
  expect(find(samples, { openNow: true })).toEqual({ names: ["open"], unknown: 1 });
});

test("open on a day finds places with any hours that day, and unknown hours are unknown", () => {
  const samples = { open: monday(["22:00", "02:00"]), closed: monday(), unknown: {} };
  expect(find(samples, { openOn: "monday" })).toEqual({ names: ["open"], unknown: 1 });
  expect(find(samples, { openOn: "tuesday" })).toEqual({ names: [], unknown: 1 }); // 1 am is Monday's night
});

test("choosing aircon finds Partial places too, and Unknown is unknown", () => {
  const samples = {
    yes: cooled("Yes"),
    partial: cooled("Partial"),
    no: cooled("No"),
    unknown: cooled("Unknown"),
    unread: {},
  };
  expect(find(samples, { aircon: ["Yes"] })).toEqual({ names: ["yes", "partial"], unknown: 2 });
  expect(find(samples, { aircon: ["No"] })).toEqual({ names: ["no"], unknown: 2 });
  expect(find(samples, { aircon: ["Yes", "No"] })).toEqual({ names: ["yes", "partial", "no"], unknown: 2 });
});

test("CDC vouchers finds places on the list or that reviews say yes to, and not found is unknown", () => {
  const samples = {
    onList: vouchers("On official list"),
    reviewsYes: vouchers("Reviews say yes"),
    reviewsNo: vouchers("Reviews say no"),
    notFound: vouchers("Not found on official list"),
    unread: {},
  };
  expect(find(samples, { cdcVouchers: true })).toEqual({ names: ["onList", "reviewsYes"], unknown: 2 });
});

test("date night finds only tagged places, and one with no tag is never unknown", () => {
  const samples = { tagged: { date_night: true }, untagged: {} } satisfies Record<string, Sample>;
  expect(find(samples, { dateNight: true })).toEqual({ names: ["tagged"], unknown: 0 });
  // The 1 is the tagged place, whose hours are unknown. The untagged one is ruled out.
  expect(find(samples, { dateNight: true, openNow: true })).toEqual({ names: [], unknown: 1 });
});

test("filters combine, and a place that one rules out is not counted as unknown", () => {
  const samples = {
    match: { ...rated(4.5), ...costs("$10–20") },
    dear: { ...rated(4.5), ...costs("$50–60") },
    dearAndUnrated: costs("$50–60"),
    cheapAndUnrated: costs("Under $10"),
    unread: {}, // both are unknown, but it is one place
  };
  expect(find(samples, { minRating: 4, spendUnder: 20 })).toEqual({ names: ["match"], unknown: 2 });
});

test("search finds places by name or by any dish the app lists", () => {
  const samples = {
    "Laksa King": {},
    menu: serves(["Katong Laksa (Large)"]),
    promotion: serves([], ["Laksa Set"]),
    liked: rated(4, 50, { order_this: ["Laksa"] }),
    disliked: rated(4, 50, { maybe_skip: ["Laksa"] }),
    other: serves(["Satay"]),
  };
  expect(find(samples, { search: " LAKSA " })).toEqual({
    names: ["Laksa King", "menu", "promotion", "liked", "disliked"],
    unknown: 0,
  });
});

test.each([
  ["creme brulee", "Crème Brûlée"],
  ["james quesadilla", "James’ Quesadillas"],
  ["tony's", "Tony’s Pizza"],
  ["tonys", "Tony’s Pizza"],
  ["pizza tony", "Tony’s Pizza"], // in any order
  ["ice time", "ICE&TIME"],
  ["burritos", "Beef Burrito"],
  ["sandwiches", "Club Sandwich"],
  ["curries", "Fish Curry"],
  ["fries", "Truffle Fries"],
  ["asti", "Moscato d'Asti"],
  ["d’asti", "Moscato d'Asti"],
  ["日茶", "日日茶 Ri Ri Cha"], // Chinese has no spaces between words
])("searching %s finds %s", (search, name) => {
  expect(find({ [name]: {} }, { search }).names).toEqual([name]);
});

test("search matches the start of words, and all of them in one name", () => {
  const samples = { grill: serves(["Steak", "Iced Tea"]), two: serves(["Chicken Pie", "Fried Rice"]) };
  expect(find(samples, { search: "tea" }).names).toEqual(["grill"]);
  expect(find({ grill: serves(["Steak"]) }, { search: "tea" }).names).toEqual([]);
  expect(find(samples, { search: "chicken rice" }).names).toEqual([]);
  expect(find({ fruit: serves(["Peach Tart"]) }, { search: "peas" }).names).toEqual([]);
});

test("a search with no letters or numbers finds everything", () => {
  expect(find({ any: {} }, { search: " ’ " }).names).toEqual(["any"]);
});

test("a place the search leaves out is not counted as unknown", () => {
  expect(find({ Laksa: {}, Satay: {} }, { search: "laksa", openNow: true })).toEqual({ names: [], unknown: 1 });
});

test("cuisines to choose from start with the four categories, then the most common first", () => {
  const places = [
    place("a", { cuisines: ["Swiss", "Malay"] }),
    place("b", { cuisines: ["Malay", "Chinese"], categories: ["Desserts"] }),
    place("c", { cuisines: ["Malay", "Chinese"] }),
    place("d", { cuisines: ["French"] }),
    place("e"),
  ];
  expect(cuisineChoices(places)).toEqual([
    "Coffee", "Matcha", "Desserts", "Drinks", "Malay", "Chinese", "French", "Swiss",
  ]);
});
