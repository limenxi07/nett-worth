// Seam: a request from the app in, the answer out, with OneMap replaced.
import { beforeEach, expect, test, vi } from "vitest";
import type { Station } from "../src/travel";
import { answer, connect } from "./start";

const SECRETS = { ONEMAP_EMAIL: "OWNER-EMAIL", ONEMAP_PASSWORD: "OWNER-PASSWORD" };
const STATIONS: Station[] = [
  { name: "Near", lat: 1.301, lon: 103.8 },
  { name: "Next", lat: 1.305, lon: 103.8 },
  { name: "Far", lat: 1.4, lon: 103.8 },
];
const NOON = Date.parse("2026-12-30T12:00:00+08:00");
const HERE = { lat: 1.3, lon: 103.8 };

/** What OneMap says. A number is an HTTP error. */
let walk: (end: string) => number | object;
let transit: (end: string) => number | object;
let found: object[];
let asked: URL[];
let signIns: number;
let goodToken: string;

const byFoot = (seconds: number) => ({ route_summary: { total_time: seconds } });
const arriving = (...minutes: number[]) => ({
  // The bus leaves later than noon, so its own duration leaves out the wait for it.
  plan: { date: NOON, itineraries: minutes.map((after) => ({ duration: 60, endTime: NOON + after * 60_000 })) },
});
const place = (address: string, postal = "NIL") => ({
  SEARCHVAL: "A BUILDING", ADDRESS: address, POSTAL: postal, LATITUDE: "1.3", LONGITUDE: "103.8",
});

const onemap = vi.fn(async (address: string | URL | Request, options?: RequestInit) => {
  const url = new URL(String(address));
  if (url.pathname.endsWith("getToken")) {
    signIns += 1;
    goodToken = `TOKEN-${signIns}`;
    const right = JSON.parse(String(options?.body)).password === "OWNER-PASSWORD";
    return Response.json(right ? { access_token: goodToken } : { error: "wrong" }, { status: right ? 200 : 401 });
  }
  asked.push(url);
  if (new Headers(options?.headers).get("Authorization") !== goodToken) return new Response("", { status: 401 });
  if (url.pathname.endsWith("search")) return Response.json({ results: found });
  const said = (url.searchParams.get("routeType") === "walk" ? walk : transit)(url.searchParams.get("end")!);
  return typeof said === "number" ? new Response("", { status: said }) : Response.json(said);
});

beforeEach(() => {
  vi.stubGlobal("setTimeout", (then: () => void) => queueMicrotask(then)); // no waiting
  walk = () => byFoot(600);
  transit = () => 404;
  found = [];
  asked = [];
  signIns = 0;
});

async function ask(body: unknown, server = connect(SECRETS, STATIONS, onemap)) {
  const request = new Request("https://app.example/api/start", { method: "POST", body: JSON.stringify(body) });
  const response = await answer(request, server);
  return { status: response.status, body: await response.json() };
}

test("gives the faster of walking and public transport to the 2 nearest stations", async () => {
  walk = (end) => byFoot(end.startsWith("1.301") ? 269 : 1800);
  transit = () => arriving(14, 11);
  expect(await ask(HERE)).toEqual({
    status: 200,
    body: {
      stations: [
        { name: "Near", minutes: 4, by: "walk" },
        { name: "Next", minutes: 11, by: "public transport" }, // the wait for the bus counts
      ],
    },
  });
});

test("asks about a weekday at 12:00, like the travel time table", async () => {
  await ask(HERE);
  const question = asked.find((url) => url.searchParams.get("routeType") === "pt")!.searchParams;
  const [month, day, year] = question.get("date")!.split("-").map(Number);
  expect(new Date(Date.UTC(year!, month! - 1, day)).getUTCDay()).toBe(3);
  expect(question.get("time")).toBe("12:00:00");
});

test("a station with no way to it is left out", async () => {
  walk = (end) => (end.startsWith("1.301") ? byFoot(60) : 404);
  expect((await ask(HERE)).body).toEqual({ stations: [{ name: "Near", minutes: 1, by: "walk" }] });
  walk = () => 404;
  expect((await ask(HERE)).status).toBe(400);
});

test("asks once more if OneMap is too busy", async () => {
  let refusals = 1;
  transit = () => (refusals-- > 0 ? 429 : arriving(3));
  expect((await ask(HERE)).body).toMatchObject({ stations: [{ minutes: 3 }, { minutes: 3 }] });
});

test.each([400, 404])("a place outside Singapore is refused, not called OneMap's error (%i)", async (status) => {
  walk = transit = () => status;
  expect((await ask({ lat: 1.4637, lon: 103.765 })).status).toBe(400); // Johor Bahru
});

test("if one question fails, no half-right times are given", async () => {
  transit = () => 429;
  const said = await ask(HERE);
  expect(said.status).toBe(502);
  expect(JSON.stringify(said)).not.toMatch(/OWNER|TOKEN/);
});

test("a wrong password fails without repeating it", async () => {
  const said = await ask(HERE, connect({ ...SECRETS, ONEMAP_PASSWORD: "MISTYPED" }, STATIONS, onemap));
  expect(said.status).toBe(502);
  expect(JSON.stringify(said)).not.toMatch(/OWNER|MISTYPED/);
});

test("signs in once, and again when OneMap ends the session", async () => {
  const server = connect(SECRETS, STATIONS, onemap);
  await ask(HERE, server);
  await ask(HERE, server);
  expect(signIns).toBe(1);
  goodToken = "a newer one"; // OneMap's last 3 days
  expect((await ask(HERE, server)).status).toBe(200);
  expect(signIns).toBe(2);
});

test("signs in again after failing to", async () => {
  const server = connect(SECRETS, STATIONS, onemap);
  onemap.mockImplementationOnce(async () => new Response("", { status: 500 }));
  expect((await ask(HERE, server)).status).toBe(502);
  expect((await ask(HERE, server)).status).toBe(200);
});

test("finds addresses, each listed once", async () => {
  found = [place("10 ANSON ROAD INTERNATIONAL PLAZA SINGAPORE 079903", "079903"), place("BEDOK MRT STATION EXIT A")];
  found.push(found[0]!);
  expect((await ask({ search: " anson " })).body).toEqual({
    places: [
      { name: "10 Anson Road International Plaza Singapore 079903", ...HERE },
      { name: "Bedok MRT Station Exit A", ...HERE },
    ],
  });
  expect(asked[0]!.searchParams.get("searchVal")).toBe("anson");
});

test("a postal code gives one place, even if several share it", async () => {
  found = [place("9 OTHER ROAD", "111111"), place("1 A STREET", "069184"), place("1 A STREET CAFE", "069184")];
  expect((await ask({ search: "069184" })).body).toEqual({ places: [{ name: "1 A Street", ...HERE }] });
});

// OneMap finds nothing for the ways of writing on the left.
test.each([
  ["Blk 703 Bedok Reservoir Road #05-12", "703 Bedok Reservoir Road"],
  ["Block 85, Bedok North St 4", "85 Bedok North St 4"],
  ["Blk85 Bedok North St 4", "85 Bedok North St 4"],
  ["1 Raffles Place, #01-01A, Singapore 048616", "048616"],
  ["S(048616)", "048616"],
  ["Blockbuster Cafe", "Blockbuster Cafe"],
])("%j is searched as %j", async (typed, searched) => {
  await ask({ search: typed });
  expect(asked[0]!.searchParams.get("searchVal")).toBe(searched);
});

test("finding nothing is not an error", async () => {
  expect(await ask({ search: "zzzz" })).toEqual({ status: 200, body: { places: [] } });
});

test.each([
  null, {}, [], { search: "" }, { search: "  " }, { search: 5 }, { search: "x".repeat(101) },
  { lat: "1.3", lon: 103.8 }, { lat: 1.3 }, { lat: 51.5, lon: -0.1 }, { lat: 1.3, lon: null },
])("refuses %j without asking OneMap", async (body) => {
  expect((await ask(body)).status).toBe(400);
  expect(asked).toEqual([]);
});
