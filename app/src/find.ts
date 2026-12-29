// Finds the places that match, and puts them in order (spec, story 10). It uses nothing from the
// browser, because the MCP connector uses it too and must give the same places in the same order.

import { isOpen } from "./hours";
import type { Day, Place } from "./places";
import type { Journey } from "./travel";

export const SORTS = ["travel time", "rating", "price"] as const;
export type Sort = (typeof SORTS)[number];

/** What to look for. A filter that is empty, null or false is off. */
export interface Query {
  search: string; // part of a place's name, or of a dish's
  cuisines: string[]; // cuisines and categories, any of which will do
  placeTypes: Place["place_type"][]; // any of these will do
  spendUnder: number | null; // dollars: 20 finds the bands up to "$10–20"
  maxMinutes: number | null;
  minRating: number | null;
  aircon: ("Yes" | "No")[]; // any of these will do. "Yes" finds Partial places too
  cdcVouchers: boolean; // on the official list, or reviews say yes
  dateNight: boolean; // has the tag
  openNow: boolean;
  openOn: Day | null; // has opening hours that day. Only the MCP connector asks this
  sort: Sort;
}

export const EVERYTHING: Query = {
  search: "",
  cuisines: [],
  placeTypes: [],
  spendUnder: null,
  maxMinutes: null,
  minRating: null,
  aircon: [],
  cdcVouchers: false,
  dateNight: false,
  openNow: false,
  openOn: null,
  sort: "travel time",
};

export interface Found {
  places: Place[];
  unknown: number; // places left out only because something a filter asks about is unknown
}

const CATEGORIES: string[] = ["Coffee", "Matcha", "Desserts", "Drinks"] satisfies Place["categories"];

/** What the cuisine filter offers: the categories, then every cuisine, the most common first. */
export function cuisineChoices(places: Place[]): string[] {
  const count = new Map<string, number>();
  for (const cuisine of places.flatMap((place) => place.cuisines ?? [])) {
    count.set(cuisine, (count.get(cuisine) ?? 0) + 1);
  }
  const cuisines = [...count.keys()].sort((a, b) => count.get(b)! - count.get(a)! || a.localeCompare(b));
  return [...CATEGORIES, ...cuisines];
}

export function findPlaces(
  places: Place[],
  journeys: Map<string, Journey>, // by place ID
  query: Query,
  now: Date,
): Found {
  const minutes = (place: Place) => journeys.get(place.id)!.minutes;
  const words = plain(query.search).split(" ").filter(Boolean);
  const matches: Place[] = [];
  let unknown = 0;
  for (const place of places) {
    if (words.length && !names(place).some((name) => hasWords(name, words))) continue;
    const answers = answersTo(query, place, minutes(place), now);
    if (answers.includes(false)) continue;
    if (answers.includes("unknown")) unknown++;
    else matches.push(place);
  }
  // Sorting keeps the order of places that are equal, so they stay the nearest first.
  const nearestFirst = matches.toSorted((a, b) => minutes(a) - minutes(b));
  return { places: sorted(nearestFirst, query.sort), unknown };
}

/** The name of a place, and of every dish the app lists for it. */
function names({ name, menu, reviews_plus }: Place): string[] {
  return [
    name,
    ...(menu?.dishes ?? []).map((dish) => dish.name),
    ...(menu?.promotions ?? []).map((dish) => dish.name),
    ...(reviews_plus?.order_this ?? []),
    ...(reviews_plus?.maybe_skip ?? []),
  ];
}

/** Whether a name has every word. A word can be the start of one, so "tea" finds "Teas" but not
 * "Steak". Chinese does not put spaces between words, so it is found anywhere. */
function hasWords(name: string, words: string[]): boolean {
  const apart = name.replace(/['’‘](\p{L}+)/gu, "$1 $1"); // so "asti" finds "d'Asti" too
  const spaced = ` ${plain(apart)} `;
  return words.every(
    (word) =>
      spaced.includes(/\p{Script=Han}/u.test(word) ? word : ` ${word}`) ||
      singulars(word).some((singular) => spaced.includes(` ${singular} `)),
  );
}

/** What a plural might be one of: "burritos", "sandwiches" and "curries" need different endings. */
function singulars(word: string): string[] {
  if (!word.endsWith("s")) return [];
  return [word.replace(/s$/, ""), word.replace(/es$/, ""), word.replace(/ies$/, "y")];
}

/** "cafe tonys" from "Café, Tony’s": no accents, apostrophes or other marks, in lower case. */
function plain(text: string): string {
  return text
    .normalize("NFKD")
    .replace(/[\p{M}'’‘]/gu, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .toLowerCase();
}

/** Whether a place passes each filter that is on. */
function answersTo(query: Query, place: Place, minutes: number, now: Date): (boolean | "unknown")[] {
  const answers: (boolean | "unknown")[] = [];
  const { cuisines, placeTypes, spendUnder, maxMinutes, minRating, aircon, cdcVouchers, dateNight, openNow } = query;
  if (cuisines.length) answers.push(hasCuisine(place, cuisines));
  if (placeTypes.length) answers.push(placeTypes.includes(place.place_type));
  if (spendUnder !== null) {
    const spend = lowestSpend(place);
    answers.push(spend === null ? "unknown" : spend < spendUnder);
  }
  if (maxMinutes !== null) answers.push(minutes <= maxMinutes);
  if (minRating !== null) {
    const rating = place.reviews_plus?.rating ?? null;
    answers.push(rating === null ? "unknown" : rating >= minRating);
  }
  if (aircon.length) {
    const answer = place.aircon?.answer ?? "Unknown";
    answers.push(answer === "Unknown" ? "unknown" : aircon.includes(answer === "No" ? "No" : "Yes"));
  }
  if (cdcVouchers) answers.push(takesVouchers(place));
  // The data does not say why a place has no tag, so it is only left out, never counted as unknown.
  if (dateNight) answers.push(place.date_night === true);
  if (openNow) answers.push(place.hours ? isOpen(place.hours, now) : "unknown");
  if (query.openOn) answers.push(place.hours ? place.hours[query.openOn].length > 0 : "unknown");
  return answers;
}

function hasCuisine(place: Place, chosen: string[]): boolean | "unknown" {
  const has: string[] = [...place.categories, ...(place.cuisines ?? [])];
  if (chosen.some((one) => has.includes(one))) return true;
  // A place's categories are always known, so only a chosen cuisine can be in doubt.
  const asksCuisine = chosen.some((one) => !CATEGORIES.includes(one));
  return place.cuisines === null && asksCuisine ? "unknown" : false;
}

function sorted(nearestFirst: Place[], sort: Sort): Place[] {
  const rating = (place: Place) => place.reviews_plus?.rating ?? -1; // so missing ones come last
  const counted = (place: Place) => place.reviews_plus?.counted ?? 0;
  const price = (place: Place) => lowestSpend(place) ?? Number.MAX_VALUE;
  switch (sort) {
    case "travel time":
      return nearestFirst;
    case "rating":
      return nearestFirst.toSorted((a, b) => rating(b) - rating(a) || counted(b) - counted(a));
    case "price":
      return nearestFirst.toSorted((a, b) => price(a) - price(b));
  }
}

/** The bottom of the spend band in dollars: 10 for "$10–20", 100 for "$100+" and 0 for "Under $10". */
function lowestSpend({ spend }: Place): number | null {
  if (!spend?.band) return null;
  return spend.band.startsWith("Under") ? 0 : Number(/\d+/.exec(spend.band)![0]);
}

/** A place missing from the official list may still take vouchers, so that is unknown, not no. */
function takesVouchers({ cdc_vouchers }: Place): boolean | "unknown" {
  if (!cdc_vouchers || cdc_vouchers.answer === "Not found on official list") return "unknown";
  return cdc_vouchers.answer !== "Reviews say no";
}
