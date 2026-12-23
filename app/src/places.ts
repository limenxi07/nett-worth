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
  order_this: string[] | null; // null means Unknown. Both empty means Not enough dish mentions
  maybe_skip: string[] | null;
  updated: string; // the date the reviews were collected
}

export interface Place {
  id: string;
  name: string;
  place_type: "Hawker" | "Restaurant" | "Bar" | "Cafe";
  cuisines: string[] | null; // null means Unknown
  categories: ("Coffee" | "Matcha" | "Desserts" | "Drinks")[];
  address: string;
  unit_number: string | null; // e.g. "#01-56" or "Stall 25"
  lat: number;
  lon: number;
  google_maps: string;
  hours: Hours | null; // null means Unknown
  basics_updated: string; // a date, e.g. "2026-12-23"
  reviews_plus: ReviewsPlus | null; // null means Unknown
}

/** Places have links, so the back button works and a place can be shared. */
export const PLACE_LINK = "#/places/";
export const linkTo = (place: Place) => PLACE_LINK + place.id;

export async function loadPlaces(): Promise<Place[]> {
  const response = await fetch("/data/places.json");
  if (!response.ok) throw new Error(`places.json gave ${response.status}`);
  return (await response.json()).places;
}
