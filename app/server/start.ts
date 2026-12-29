// The live part of travel time: finds an address, and how long it takes from there to the 2 nearest
// stations (spec 6.3). It runs on Cloudflare, not in the browser, because it signs in to OneMap with
// the owner's account. Nothing it answers with may include that account or OneMap's token.

import { type NamedPoint, nearestStations, type Point, type Station, type WayToStation } from "../src/travel";

const ONEMAP = "https://www.onemap.gov.sg/api";
const TIMEOUT = 8_000; // milliseconds
const BUSY_WAIT = 1_000; // milliseconds before asking again, if OneMap is too busy
export const LONGEST_SEARCH = 100; // characters
const SINGAPORE = { south: 1.15, north: 1.48, west: 103.59, east: 104.1 };

export interface Secrets {
  ONEMAP_EMAIL: string;
  ONEMAP_PASSWORD: string;
}

export interface OneMap {
  search(words: string): Promise<NamedPoint[]>;
  /** Empty if there is no way, such as from Johor Bahru. */
  waysToStations(from: Point): Promise<WayToStation[]>;
}

/** What the app asks: `{search: "1 Raffles Place"}`, or `{lat, lon}` for the ways to stations. */
export async function answer(request: Request, onemap: OneMap): Promise<Response> {
  const asked = await request.json().catch(() => null);
  try {
    const words = typeof asked?.search === "string" ? asked.search.trim() : "";
    if (words && words.length <= LONGEST_SEARCH) {
      return Response.json({ places: await onemap.search(words) });
    }
    if (isInSingapore(asked)) {
      const stations = await onemap.waysToStations({ lat: asked.lat, lon: asked.lon });
      if (stations.length) return Response.json({ stations });
    }
  } catch (error) {
    console.error(String(error)); // never has the account, or where the user is
    return Response.json({ error: "OneMap did not answer." }, { status: 502 });
  }
  return Response.json({ error: "Send a search, or a lat and lon in Singapore." }, { status: 400 });
}

export function isInSingapore(point: Partial<Point> | null): point is Point {
  const { lat, lon } = point ?? {};
  if (typeof lat !== "number" || typeof lon !== "number") return false;
  return lat > SINGAPORE.south && lat < SINGAPORE.north && lon > SINGAPORE.west && lon < SINGAPORE.east;
}

// OneMap's answer, or null if it has none, such as when there is no way on foot.
type Ask = (service: string, question: Record<string, string>) => Promise<any>;

class SignedOut extends Error {}

export function connect(secrets: Secrets, stations: Station[], send: typeof fetch = fetch): OneMap {
  // It lasts 3 days, so it is kept for later requests. Only the finished token is, because Cloudflare
  // does not let a request wait for something that another one started.
  let token: string | undefined;

  async function signIn(): Promise<string> {
    const response = await send(`${ONEMAP}/auth/post/getToken`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: secrets.ONEMAP_EMAIL, password: secrets.ONEMAP_PASSWORD }),
      signal: AbortSignal.timeout(TIMEOUT),
    });
    const { access_token } = response.ok ? await response.json() : {};
    if (!access_token) throw new Error(`OneMap refused the sign-in (${response.status}).`);
    return access_token;
  }

  /** Do some work that asks OneMap questions, signing in first if needed. */
  async function signedIn<T>(work: (ask: Ask) => Promise<T>): Promise<T> {
    const old = token;
    token ??= await signIn();
    try {
      return await work(askWith(token));
    } catch (error) {
      if (!old || !(error instanceof SignedOut)) throw error;
      token = await signIn();
      return work(askWith(token));
    }
  }

  function askWith(token: string): Ask {
    return async (service, question) => {
      const ask = () =>
        send(`${ONEMAP}/${service}?${new URLSearchParams(question)}`, {
          headers: { Authorization: token },
          signal: AbortSignal.timeout(TIMEOUT),
        });
      let response = await ask();
      if (response.status === 429) {
        await new Promise((resolve) => setTimeout(resolve, BUSY_WAIT));
        response = await ask();
      }
      if (response.status === 404 || response.status === 400) return null; // 400 is outside Singapore
      if (response.status === 401) throw new SignedOut("OneMap ended the session.");
      if (!response.ok) throw new Error(`OneMap refused a question (${response.status}).`);
      return response.json();
    };
  }

  return {
    async search(typed) {
      const postalCode = /(?<!\d)\d{6}(?!\d)/.exec(typed)?.[0]; // enough by itself
      const words = postalCode ?? asOneMapWrites(typed);
      const question = { searchVal: words, returnGeom: "Y", getAddrDetails: "Y", pageNum: "1" };
      const found = await signedIn((ask) => ask("common/elastic/search", question));
      let results: Record<string, string>[] = found?.results ?? [];
      // Every business in a building is listed, but a postal code is one building.
      if (postalCode) results = results.filter((one) => one.POSTAL === postalCode).slice(0, 1);
      const places = results.map((one) => ({
        name: tidy(one.ADDRESS!),
        lat: Number(one.LATITUDE),
        lon: Number(one.LONGITUDE),
      }));
      return [...new Map(places.map((place) => [place.name, place])).values()];
    },

    async waysToStations(from) {
      const nearest = nearestStations(from, stations);
      const ways = await signedIn((ask) =>
        Promise.all(nearest.map((station) => fastestWay(ask, from, station))),
      );
      return ways.filter((way) => way.minutes < Infinity);
    },
  };
}

async function fastestWay(ask: Ask, from: Point, station: Station): Promise<WayToStation> {
  const [start, end] = [from, station].map(({ lat, lon }) => `${lat},${lon}`) as [string, string];
  const [onFoot, riding] = await Promise.all([walk(ask, start, end), ride(ask, start, end)]);
  return riding < onFoot
    ? { name: station.name, minutes: Math.round(riding), by: "public transport" }
    : { name: station.name, minutes: Math.round(onFoot), by: "walk" };
}

/** Minutes on foot, or Infinity if there is no way. */
async function walk(ask: Ask, start: string, end: string): Promise<number> {
  const found = await ask("public/routingsvc/route", { start, end, routeType: "walk" });
  return found ? found.route_summary.total_time / 60 : Infinity;
}

/** Minutes by bus or train, or Infinity if there is none. They are counted from 12:00 until
 * arriving, so the wait for the first bus is included. */
async function ride(ask: Ask, start: string, end: string): Promise<number> {
  const found = await ask("public/routingsvc/route", {
    start,
    end,
    routeType: "pt",
    mode: "TRANSIT",
    date: nextWednesday(),
    time: "12:00:00",
    maxWalkDistance: "1000",
    numItineraries: "3",
  });
  if (!found) return Infinity;
  const arrivals = found.plan.itineraries.map((one: { endTime: number }) => one.endTime);
  return (Math.min(...arrivals) - found.plan.date) / 60_000;
}

/** An ordinary weekday, as in the travel time table, written the way OneMap wants it: 12-30-2026. */
function nextWednesday(): string {
  const day = new Date(Date.now() + 8 * 3_600_000); // Singapore's date, read as UTC below
  day.setUTCDate(day.getUTCDate() + ((3 - day.getUTCDay() + 7) % 7 || 7));
  const [year, month, date] = day.toISOString().slice(0, 10).split("-");
  return `${month}-${date}-${year}`;
}

/** OneMap finds "703 Bedok Reservoir Road", but not "Blk 703 Bedok Reservoir Road, #05-12". */
function asOneMapWrites(address: string): string {
  return address
    .replace(/\b(blk|block)\.?\s*(?=\d)/gi, "")
    .replace(/#\s*\w+-\w+/g, "")
    .replace(/[,()]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/** OneMap writes addresses in capitals. */
function tidy(address: string): string {
  return address
    .toLowerCase()
    .replace(/(^|[\s(/-])[a-z]/g, (start) => start.toUpperCase())
    .replace(/\b(mrt|lrt|hdb)\b/gi, (word) => word.toUpperCase());
}
