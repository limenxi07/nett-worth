// Asks this app's own server function about starting points. Only that function talks to OneMap.
import { type Point, roughStart, type Start, type TravelTable } from "./travel";

export const DEFAULT_START = "Raffles Place";
const TIMEOUT = 20_000; // milliseconds

async function ask(question: object, signal: AbortSignal): Promise<any> {
  const response = await fetch("/api/start", {
    method: "POST", // so that where the user is does not end up in an address or a log
    body: JSON.stringify(question),
    signal: AbortSignal.any([signal, AbortSignal.timeout(TIMEOUT)]),
  });
  if (!response.ok) throw new Error(`/api/start gave ${response.status}`);
  return response.json();
}

export async function searchPlaces(search: string, signal: AbortSignal): Promise<(Point & { name: string })[]> {
  return (await ask({ search }, signal)).places;
}

/** Never fails: without OneMap, the times to the stations are estimated and marked as rough. */
export async function startFrom(
  name: string,
  { lat, lon }: Point,
  table: TravelTable,
  signal: AbortSignal,
): Promise<Start> {
  try {
    const { stations } = await ask({ lat, lon }, signal);
    return { name, lat, lon, stations, rough: false };
  } catch {
    return roughStart(name, { lat, lon }, table);
  }
}

export async function loadTravelTable(): Promise<TravelTable> {
  const response = await fetch("/data/stations.json");
  if (!response.ok) throw new Error(`stations.json gave ${response.status}`);
  return response.json();
}
