// The shape of /data/places.json, which `make places` writes. Every field must be marked Shown in
// nettworth/public_fields.py, or the build fails.

export const DAYS = [
  "monday",
  "tuesday",
  "wednesday",
  "thursday",
  "friday",
  "saturday",
  "sunday",
] as const;
export type Day = (typeof DAYS)[number];

/** Opening and closing times, e.g. ["18:00", "02:00"], which closes the next day. */
export type Times = [string, string];
/** An empty list means closed that day. */
export type Hours = Record<Day, Times[]>;

export interface ReviewsPlus {
  rating: number | null; // null means Not enough data
  counted: number;
  oldest: string | null; // dates of the oldest and newest reviews counted, if any were
  newest: string | null;
  freebies_for_reviews: boolean;
  order_this: string[] | null; // null means Unknown. Nothing is shown for an empty list
  maybe_skip: string[] | null;
  updated: string; // the date the reviews were collected
}

export type DishType = "Main" | "Side" | "Dessert" | "Drink" | "Other";
export type Charges =
  | "Nett on menu"
  | "Charges added"
  | "Service charge added"
  | "GST added"
  | "Assumed nett"
  | "Charges estimated";

export interface Priced {
  name: string;
  description: string | null; // null if the menu does not describe it
  nett_price: number; // dollars
  estimated: boolean; // shown with "est."
}

export interface Menu {
  dishes: (Priced & { type: DishType })[]; // an empty list means No menu found
  charges: Charges | null; // null if no menu was found
  photo_posted: string | null; // a date. null means Photo date unknown, unless there is a website
  // Set if the menu came from the place's website, not from photos. With no dishes, it links to a
  // menu that could not be read.
  website: string | null;
  promotions: (Priced & { month: string | null })[]; // e.g. "2026-11". null means unknown
  updated: string; // the date its photos were collected, or its website was read
}

export interface Spend {
  band: string | null; // e.g. "$10–20". null means Unknown
  estimated: boolean;
  source: "From menu" | "From menu, no drink prices" | "From Google, charges unknown" | null;
  may_have_changed: boolean;
  updated: string;
}

export interface Aircon {
  answer: "Yes" | "No" | "Partial" | "Unknown";
  review_count: number; // how many reviews and photos were evidence, whatever they said
  photo_count: number;
  // Set if the answer is only what is usual for the building, because there is no evidence, too
  // little to overrule it, or it disagrees
  source: "Usual for its hawker centre" | "Usual for its mall" | null;
  updated: string;
}

export interface Vouchers {
  answer: "On official list" | "Reviews say yes" | "Reviews say no" | "Not found on official list";
  review_count: number; // how many reviews say so. 0 if it is from the list or the owner
  // Of the latest of those reviews, or the day the list was checked. null if the owner says what reviews say
  date: string | null;
}

export interface PeakTimes {
  // Up to 2 days, busiest first, e.g. "Fri, lunch (12–2 pm)". Empty if Google has no popular times
  busiest: string[];
  // Mealtimes at which 3 or more reviews mention queues, if Google has no popular times
  queue_mealtimes: ("Breakfast" | "Lunch" | "Tea" | "Dinner" | "Supper")[];
  updated: string; // the date the popular times or reviews were collected
}

export interface Place {
  id: string;
  name: string;
  place_type: "Hawker" | "Restaurant" | "Bar" | "Cafe";
  cuisines: string[] | null; // null means Unknown. Nothing is shown for it
  categories: ("Coffee" | "Matcha" | "Desserts" | "Drinks")[];
  // The tag, or null for none, which must never be shown or read as "unsuitable" or "not assessed"
  date_night: true | null;
  address: string;
  unit_number: string | null; // e.g. "#01-56" or "Stall 25"
  lat: number;
  lon: number;
  google_maps: string;
  // The 2 nearest, shortest walk first. null means OneMap has not timed the walks
  nearest_stations: { name: string; walking_minutes: number }[] | null;
  hours: Hours | null; // null means Unknown
  basics_updated: string; // a date, e.g. "2026-12-23"
  reviews_plus: ReviewsPlus | null; // null means Unknown
  menu: Menu | null; // null means Unknown, because nobody has looked for one
  spend: Spend | null; // null means Unknown, for the same reason
  aircon: Aircon | null; // null means Unknown, because nobody has worked it out
  cdc_vouchers: Vouchers | null; // null means Unknown, because the official list was never fetched
  peak_times: PeakTimes | null; // null means Unknown, because some reviews were not read
}

/** Places have links, so the back button works and a place can be shared. */
export const PLACE_LINK = "#/places/";
export const linkTo = (place: Place) => PLACE_LINK + place.id;

export async function loadPlaces(): Promise<Place[]> {
  const response = await fetch("/data/places.json");
  if (!response.ok) throw new Error(`places.json gave ${response.status}`);
  return (await response.json()).places;
}
