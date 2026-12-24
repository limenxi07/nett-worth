// Asks this app's own server function about starting points. Only that function talks to OneMap.
import { type NamedPoint, type Point, roughStart, type Start, type TravelTable } from "./travel";

export const DEFAULT_START = "Raffles Place";
const TIMEOUT = 20_000; // milliseconds

export class OutsideSingapore extends Error {}

async function ask(question: object, signal: AbortSignal): Promise<any> {
  const giveUp = new AbortController(); // AbortSignal.any would need an iPhone from 2024
  const stop = () => giveUp.abort();
  signal.addEventListener("abort", stop);
  const timer = setTimeout(stop, TIMEOUT);
  try {
    const response = await fetch("/api/start", {
      method: "POST", // so that where the user is does not end up in an address or a log
      body: JSON.stringify(question),
      signal: giveUp.signal,
    });
    if (response.status === 400) throw new OutsideSingapore();
    if (!response.ok) throw new Error(`/api/start gave ${response.status}`);
    return await response.json();
  } finally {
    clearTimeout(timer);
    signal.removeEventListener("abort", stop);
  }
}

export async function searchPlaces(search: string, signal: AbortSignal): Promise<NamedPoint[]> {
  return (await ask({ search }, signal)).places;
}

/** Without OneMap, the times to the stations are estimated and marked as rough. Fails only if the
 * point is outside Singapore. */
export async function startFrom(
  name: string,
  { lat, lon }: Point,
  table: TravelTable,
  signal: AbortSignal,
): Promise<Start> {
  try {
    const { stations } = await ask({ lat, lon }, signal);
    return { name, lat, lon, stations, rough: false };
  } catch (error) {
    if (error instanceof OutsideSingapore) throw error;
    return roughStart(name, { lat, lon }, table);
  }
}

export async function loadTravelTable(): Promise<TravelTable> {
  const response = await fetch("/data/stations.json");
  if (!response.ok) throw new Error(`stations.json gave ${response.status}`);
  return response.json();
}
