// Works out how long it takes to reach a place (spec 6.3). It uses nothing from the browser, because
// the server function uses it too, and the MCP connector will.
//
// A journey has three parts: from the starting point to a station, from there to a station near the
// place, and the walk from that one. There are 2 stations at each end, so 4 ways to go. The fastest
// is used, because the nearest station may be on the wrong line.

import type { Place } from "./places";

export interface Point {
  lat: number;
  lon: number;
}

export interface NamedPoint extends Point {
  name: string;
}

export type Station = NamedPoint;

/** The shape of /data/stations.json, which `make stations` writes. */
export interface TravelTable {
  stations: Station[];
  /** minutes[a][b] is from the station at position a to the one at b, waits included. */
  minutes: (number | null)[][];
}

/** How to get from the starting point to a station. */
export interface WayToStation {
  name: string;
  minutes: number;
  by: "walk" | "public transport";
}

export interface Start extends NamedPoint {
  stations: WayToStation[];
  rough: boolean; // OneMap did not answer, so the times to the stations are estimates
}

export interface Journey {
  minutes: number;
  rough: boolean; // shown as "rough estimate"
  walkOnly: boolean;
  route: string; // e.g. "Bedok → Tanjong Pagar, then 4 min walk", or "walk"
}

const STATIONS_EACH = 2;
const LONGEST_WALK_M = 1500; // in a straight line, for a journey with no station
const STREETS = 1.3; // how much longer streets are than a straight line
const WALK_M_PER_MINUTE = 80;
const EARTH_RADIUS_M = 6_371_000;

/** Straight-line distance over the Earth's surface (haversine formula). */
function distanceM(a: Point, b: Point): number {
  const radians = (degrees: number) => (degrees * Math.PI) / 180;
  const [lat, lon] = [radians(b.lat - a.lat), radians(b.lon - a.lon)];
  const part =
    Math.sin(lat / 2) ** 2 +
    Math.cos(radians(a.lat)) * Math.cos(radians(b.lat)) * Math.sin(lon / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.sqrt(part));
}

/** Minutes on foot, estimated from the distance. */
function estimatedWalk(a: Point, b: Point): number {
  return Math.round((distanceM(a, b) * STREETS) / WALK_M_PER_MINUTE);
}

export function nearestStations(point: Point, stations: Station[]): Station[] {
  return stations
    .map((station) => ({ station, metres: distanceM(point, station) }))
    .sort((a, b) => a.metres - b.metres)
    .slice(0, STATIONS_EACH)
    .map(({ station }) => station);
}

/** Starting at a station needs no question to OneMap. The table already allows for walking to
 * another station nearby, so only this one is tried. */
export function startAtStation(station: Station): Start {
  return { ...station, stations: [{ name: station.name, minutes: 0, by: "walk" }], rough: false };
}

/** For when OneMap does not answer. */
export function roughStart(name: string, { lat, lon }: Point, table: TravelTable): Start {
  const here = { lat, lon };
  const stations = nearestStations(here, table.stations).map((station) => ({
    name: station.name,
    minutes: estimatedWalk(here, station),
    by: "walk" as const,
  }));
  return { name, ...here, stations, rough: true };
}

export function journey(
  place: Pick<Place, "lat" | "lon" | "nearest_stations">,
  start: Start,
  table: TravelTable,
): Journey {
  const position = positions(table);
  const toPlace =
    place.nearest_stations ??
    nearestStations(place, table.stations).map((station) => ({
      name: station.name,
      walking_minutes: estimatedWalk(station, place),
    }));
  const rough = start.rough || !place.nearest_stations;

  const direct = distanceM(start, place) <= LONGEST_WALK_M ? estimatedWalk(start, place) : Infinity;
  let best: Journey | undefined;
  let walkIsKnown = false;
  for (const first of start.stations) {
    for (const last of toPlace) {
      const ride = table.minutes[position.get(first.name)!]?.[position.get(last.name)!];
      if (ride == null) continue; // there is no way between them
      const minutes = first.minutes + ride + last.walking_minutes;
      const walkOnly = first.minutes === 0 && first.name === last.name; // from the place's own station
      walkIsKnown ||= walkOnly;
      if (best && best.minutes <= minutes) continue;
      if (walkOnly) {
        best = { minutes, rough, walkOnly, route: "walk" };
        continue;
      }
      const stations = first.name === last.name ? first.name : `${first.name} → ${last.name}`;
      const route = `${wayTo(first)}${stations}, then ${walkOf(last.walking_minutes)}`;
      best = { minutes, rough, walkOnly, route };
    }
  }

  if (!best) return { minutes: estimatedWalk(start, place), rough: true, walkOnly: true, route: "walk" };
  if (walkIsKnown || best.minutes <= direct) return best;
  return { minutes: direct, rough, walkOnly: true, route: rough ? "walk" : "walk, time estimated" };
}

function walkOf(minutes: number): string {
  return `${minutes || "under 1"} min walk`;
}

function wayTo({ minutes, by }: WayToStation): string {
  if (minutes === 0) return "";
  return by === "walk" ? `${walkOf(minutes)} to ` : `${minutes} min by ${by} to `;
}

const known = new WeakMap<TravelTable, Map<string, number>>();

/** Where each station is in the table. Worked out once, because every place needs it. */
function positions(table: TravelTable): Map<string, number> {
  let found = known.get(table);
  if (!found) {
    found = new Map(table.stations.map(({ name }, position) => [name, position]));
    known.set(table, found);
  }
  return found;
}

/** "bedok" from "Bedok MRT station". */
function stationWords(typed: string): string {
  return typed.toLowerCase().replace(/\b(mrt|lrt|station)\b/g, "").trim().replace(/\s+/g, " ");
}

/** The station with exactly this name. */
export function stationNamed(typed: string, stations: Station[]): Station | undefined {
  return stations.find((station) => station.name.toLowerCase() === stationWords(typed));
}

/** The stations whose name has what was typed, those that start with it first. */
export function findStations(typed: string, stations: Station[]): Station[] {
  const words = stationWords(typed);
  if (words.length < 2) return [];
  const at = (station: Station) => station.name.toLowerCase().indexOf(words);
  return stations
    .filter((station) => at(station) >= 0)
    .sort((a, b) => Number(at(a) > 0) - Number(at(b) > 0) || a.name.length - b.name.length)
    .slice(0, 5);
}
