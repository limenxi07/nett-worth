import { expect, test } from "vitest";
import type { Place } from "./places";
import { findStations, journey, nearestStations, stationNamed, type Start, startAtStation, type TravelTable } from "./travel";

// A made-up network. 0.009 degrees of latitude is 1 km.
const TABLE: TravelTable = {
  stations: [
    { name: "Home", lat: 1.4, lon: 103.8 },
    { name: "Home North", lat: 1.41, lon: 103.8 },
    { name: "Work", lat: 1.3, lon: 103.8 },
    { name: "Work South", lat: 1.29, lon: 103.8 },
  ],
  minutes: [
    [0, 5, 20, 30],
    [5, 0, 12, 40],
    [21, 13, 0, 4],
    [31, 41, 4, 0],
  ],
};

type Located = Pick<Place, "lat" | "lon" | "nearest_stations">;
const place = (changes: Partial<Located> = {}): Located => ({
  lat: 1.302,
  lon: 103.8,
  nearest_stations: [
    { name: "Work", walking_minutes: 6 },
    { name: "Work South", walking_minutes: 9 },
  ],
  ...changes,
});
const start = (changes: Partial<Start> = {}): Start => ({
  name: "1 Home St",
  lat: 1.405,
  lon: 103.8,
  stations: [
    { name: "Home", minutes: 7, by: "walk" },
    { name: "Home North", minutes: 9, by: "public transport" },
  ],
  rough: false,
  ...changes,
});

test.each([
  // Minutes to each start station, then from each end station, and the fastest way.
  [[7, 9], [6, 9], 27, "Home North", "Work"], // 9 + 12 + 6
  [[7, 16], [6, 9], 33, "Home", "Work"], // 7 + 20 + 6
  [[2, 30], [30, 1], 33, "Home", "Work South"], // 2 + 30 + 1
  [[40, 2], [40, 1], 43, "Home North", "Work South"], // 2 + 40 + 1
])("the fastest of the 4 station pairs is used: %j and %j", (toStart, fromEnd, minutes, from, to) => {
  const found = journey(
    place({
      nearest_stations: [
        { name: "Work", walking_minutes: fromEnd[0]! },
        { name: "Work South", walking_minutes: fromEnd[1]! },
      ],
    }),
    start({
      stations: [
        { name: "Home", minutes: toStart[0]!, by: "walk" },
        { name: "Home North", minutes: toStart[1]!, by: "walk" },
      ],
    }),
    TABLE,
  );
  expect(found.minutes).toBe(minutes);
  expect(found.route).toContain(`${from} → ${to}, then`);
});

test("the direction of travel matters", () => {
  const found = journey(
    place({ lat: 1.41, nearest_stations: [{ name: "Home", walking_minutes: 0 }] }),
    startAtStation(TABLE.stations[2]!),
    TABLE,
  );
  expect(found.minutes).toBe(21); // not 20, which is the other way
});

test("the route says how to reach the first station, unless you start there", () => {
  expect(journey(place(), start(), TABLE).route).toBe(
    "9 min by public transport to Home North → Work, then 6 min walk",
  );
  expect(journey(place(), startAtStation(TABLE.stations[0]!), TABLE).route).toBe(
    "Home → Work, then 6 min walk",
  );
});

test("a pair with no way between them is not used", () => {
  const none = { ...TABLE, minutes: TABLE.minutes.map((row) => row.map(() => null)) };
  none.minutes[0]![3] = 30 as never;
  expect(journey(place(), start(), none).route).toContain("Home → Work South");
});

test("from the place's own station, only the walk is left", () => {
  const found = journey(place(), startAtStation(TABLE.stations[2]!), TABLE);
  expect(found).toEqual({ minutes: 6, rough: false, walkOnly: true, route: "walk" });
});

test("a train is used from the place's own station if it is faster than its walk", () => {
  const stations = [{ name: "Work", walking_minutes: 12 }, { name: "Work South", walking_minutes: 1 }];
  const found = journey(place({ nearest_stations: stations }), startAtStation(TABLE.stations[2]!), TABLE);
  expect(found).toMatchObject({ minutes: 5, route: "Work → Work South, then 1 min walk" }); // 4 + 1
});

test("a walk that OneMap timed is not replaced by a shorter estimate", () => {
  const far = place({ nearest_stations: [{ name: "Work", walking_minutes: 9 }] }); // 222 m, so 4 by estimate
  expect(journey(far, startAtStation(TABLE.stations[2]!), TABLE)).toMatchObject({ minutes: 9, route: "walk" });
});

test("a place within 1.5 km shows the direct walk if it is faster", () => {
  const near = start({ lat: 1.3065, stations: [{ name: "Work", minutes: 9, by: "walk" }] });
  // 500 m in a straight line × 1.3 at 80 m a minute is 8 minutes. By the station it is 15.
  expect(journey(place(), near, TABLE)).toEqual({
    minutes: 8,
    rough: false,
    walkOnly: true,
    route: "walk, time estimated",
  });
  expect(journey(place(), { ...near, rough: true }, TABLE).route).toBe("walk"); // already marked rough
  const close = place({ nearest_stations: [{ name: "Work", walking_minutes: 0 }] });
  const beside = { ...near, stations: [{ name: "Work", minutes: 1, by: "walk" as const }] };
  expect(journey(close, beside, TABLE).minutes).toBe(1);
});

test("a place over 1.5 km away never shows a direct walk", () => {
  const slow = [{ name: "Work", minutes: 90, by: "walk" as const }];
  const at = (km: number) => start({ lat: 1.302 + km * 0.008993, stations: slow });
  expect(journey(place(), at(1.49), TABLE).minutes).toBe(24);
  expect(journey(place(), at(1.51), TABLE).minutes).toBe(96);
});

test("a journey from estimated times is a rough estimate", () => {
  expect(journey(place(), start({ rough: true }), TABLE).rough).toBe(true);
});

test("a place whose stations are not known uses straight lines, as a rough estimate", () => {
  const found = journey(place({ nearest_stations: null }), startAtStation(TABLE.stations[0]!), TABLE);
  // Work is 222 m away, so 4 minutes on foot.
  expect(found).toMatchObject({ minutes: 24, rough: true, route: "Home → Work, then 4 min walk" });
});

test("the nearest stations to a point come nearest first", () => {
  const found = nearestStations({ lat: 1.297, lon: 103.8 }, TABLE.stations);
  expect(found.map((station) => station.name)).toEqual(["Work", "Work South"]);
});

test.each([
  ["home", ["Home", "Home North"]],
  ["  NORTH ", ["Home North"]],
  ["Work MRT station", ["Work", "Work South"]],
  ["south lrt", ["Work South"]],
  ["h", []], // too short to be useful
  ["Mars", []],
  ["mrt", []],
])("typing %j finds stations %j", (typed, names) => {
  expect(findStations(typed, TABLE.stations).map((station) => station.name)).toEqual(names);
});

test.each([
  ["Work", "Work"],
  [" work MRT Station ", "Work"],
  ["Work S", undefined],
  ["1 Work Road", undefined],
])("%j is the whole name of station %j", (typed, name) => {
  expect(stationNamed(typed, TABLE.stations)?.name).toBe(name);
});

test("working out and sorting 200 places is far under 50 ms", () => {
  const stations = Array.from({ length: 184 }, (_, n) => ({ name: `S${n}`, lat: 1.3 + n / 1000, lon: 103.8 }));
  const table = { stations, minutes: stations.map((_, a) => stations.map((_, b) => Math.abs(a - b) * 2)) };
  const places = Array.from({ length: 200 }, (_, n) =>
    place({
      nearest_stations: [
        { name: `S${n % 184}`, walking_minutes: n % 13 },
        { name: `S${(n * 7) % 184}`, walking_minutes: n % 11 },
      ],
    }),
  );
  const from = start({ stations: [100, 101].map((n) => ({ name: `S${n}`, minutes: 5, by: "walk" })) });
  const times = Array.from({ length: 5 }, () => {
    const began = performance.now();
    places.map((one) => journey(one, from, table)).sort((a, b) => a.minutes - b.minutes);
    return performance.now() - began;
  });
  expect(Math.min(...times)).toBeLessThan(5); // so that a phone 10 times slower still has time
});
