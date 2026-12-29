// The app's own times for whole journeys, for nettworth/eval_journeys.py to compare with OneMap's.
// It calls the code the app uses and works nothing out itself, so the check is of the real app.
import type { OneMap } from "../server/start";
import type { Place } from "../src/places";
import { journey, type Journey, type Point, type TravelTable } from "../src/travel";

export { connect } from "../server/start";

export interface Question {
  start: Point;
  place: Pick<Place, "lat" | "lon" | "nearest_stations">;
}

/** One answer for each question, or null where the app would find no way to any station. */
export async function appJourneys(
  questions: Question[],
  onemap: OneMap,
  table: TravelTable,
  pause = 1_000, // milliseconds after each question, to go easy on OneMap
): Promise<(Journey | null)[]> {
  const found: (Journey | null)[] = [];
  for (const { start, place } of questions) {
    const stations = await onemap.waysToStations(start);
    found.push(stations.length ? journey(place, { name: "", ...start, stations, rough: false }, table) : null);
    await new Promise((resolve) => setTimeout(resolve, pause));
  }
  return found;
}
