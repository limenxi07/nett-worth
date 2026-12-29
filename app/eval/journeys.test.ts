// Seam: questions in, the app's journeys out, with OneMap replaced.
import { expect, test } from "vitest";
import type { OneMap } from "../server/start";
import type { TravelTable } from "../src/travel";
import { appJourneys } from "./journeys";

const TABLE: TravelTable = {
  stations: [
    { name: "Home", lat: 1.4, lon: 103.8 },
    { name: "Work", lat: 1.3, lon: 103.8 },
  ],
  minutes: [
    [0, 20],
    [21, 0],
  ],
};
const PLACE = { lat: 1.301, lon: 103.8, nearest_stations: [{ name: "Work", walking_minutes: 3 }] };
const SEA = { lat: 1.2, lon: 103.9 };

const onemap: OneMap = {
  search: async () => [],
  waysToStations: async ({ lat }) => (lat === SEA.lat ? [] : [{ name: "Home", minutes: 7, by: "walk" }]),
};

test("each journey is the app's: to the station, the table's minutes, then the walk to the place", async () => {
  const start = { lat: 1.405, lon: 103.8 };
  const found = await appJourneys([{ start, place: PLACE }, { start: SEA, place: PLACE }], onemap, TABLE, 0);
  expect(found[0]).toMatchObject({ minutes: 30, rough: false, route: "7 min walk to Home → Work, then 3 min walk" });
  expect(found[1]).toBeNull(); // the app finds no way from there
});
