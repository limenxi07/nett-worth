// Seam: an HTTP request from an AI assistant in, the answer out, with OneMap replaced.
import { beforeEach, expect, test, vi } from "vitest";
import published from "../public/data/places.json";
import table from "../public/data/stations.json";
import type { Place } from "../src/places";
import { connector } from "./mcp";
import type { OneMap } from "./start";

const PLACES = published.places as unknown as Place[];
const SATURDAY_NOON = new Date("2026-12-26T12:00:00+08:00");
const TODAY = "2026-07-28"; // the newest version of MCP

const onemap = { search: vi.fn<OneMap["search"]>(), waysToStations: vi.fn<OneMap["waysToStations"]>() };
let answer: ReturnType<typeof connector>;

beforeEach(() => {
  onemap.search.mockReset().mockResolvedValue([]);
  onemap.waysToStations.mockReset().mockResolvedValue([{ name: "Bedok", minutes: 7, by: "walk" }]);
  vi.spyOn(console, "error").mockImplementation(() => {});
  answer = connector(PLACES, table, onemap, () => SATURDAY_NOON);
});

/** What an assistant sends. Newer ones repeat the version, method and tool in the headers. */
function ask(method: string, params: object = {}, headers: Record<string, string> = {}): Request {
  const _meta = {
    "io.modelcontextprotocol/protocolVersion": TODAY,
    "io.modelcontextprotocol/clientInfo": { name: "test", version: "1" },
    "io.modelcontextprotocol/clientCapabilities": {},
  };
  const name = (params as { name?: string }).name;
  return post({ jsonrpc: "2.0", id: 1, method, params: { ...params, _meta } }, {
    "MCP-Protocol-Version": TODAY,
    "Mcp-Method": method,
    ...(name ? { "Mcp-Name": name } : {}),
    ...headers,
  });
}

function post(body: unknown, headers: Record<string, string> = {}): Request {
  return new Request("https://app.example/mcp", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", ...headers },
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
}

async function use(tool: string, args: object, by = answer) {
  const response = await by(ask("tools/call", { name: tool, arguments: args }));
  const { result } = await response.json();
  const { text } = result.content[0];
  return result.isError ? { refused: text as string } : JSON.parse(text);
}
const names = async (args: object) => (await use("find_places", args)).places.map((place: Place) => place.name);

test("offers two tools that only read, and says which filters there are", async () => {
  const { result } = await (await answer(ask("tools/list"))).json();
  expect(result.tools.map((tool: { name: string }) => tool.name)).toEqual(["find_places", "get_place"]);
  for (const tool of result.tools) expect(tool.annotations.readOnlyHint).toBe(true);
  expect(Object.keys(result.tools[0].inputSchema.properties)).toEqual([
    "start", "search", "cuisines", "place_types", "spend_under", "max_minutes", "min_rating", "aircon",
    "cdc_vouchers", "date_night", "open_now", "open_on", "sort", "limit", "skip",
  ]);
  expect(result.tools[0].inputSchema.required ?? []).toEqual([]);
});

test("answers assistants that still use the older version of MCP", async () => {
  const params = { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "old", version: "1" } };
  const hello = await answer(post({ jsonrpc: "2.0", id: 1, method: "initialize", params }));
  expect(hello.status).toBe(200);
  expect(await hello.text()).toContain('"protocolVersion":"2025-06-18"');
  const call = { name: "find_places", arguments: { limit: 1 } };
  const said = await answer(
    post({ jsonrpc: "2.0", id: 2, method: "tools/call", params: call }, { "MCP-Protocol-Version": "2025-06-18" }),
  );
  expect(await said.text()).toContain("in_words");
});

test("with nothing asked, gives every place from Raffles Place, the nearest first, like the app", async () => {
  const said = await use("find_places", {});
  expect(said).toMatchObject({ start: "Raffles Place", matching: PLACES.length, left_out_because_unknown: 0 });
  const minutes = said.places.map((place: { travel: { minutes: number } }) => place.travel.minutes);
  expect(minutes).toEqual(minutes.toSorted((a: number, b: number) => a - b));
  expect(onemap.search).not.toHaveBeenCalled();
});

test("a long list can be read in parts", async () => {
  const all = await names({});
  expect([...(await names({ limit: 12 })), ...(await names({ limit: 12, skip: 12 }))]).toEqual(all);
  expect(await use("find_places", { limit: 1, skip: 99 })).toMatchObject({ matching: PLACES.length, places: [] });
});

test("open on a day, and open now, use the listed hours", async () => {
  const closed = PLACES.filter((place) => place.hours?.saturday.length === 0).map((place) => place.name);
  expect(closed.length).toBeGreaterThan(0);
  const open = await names({ open_on: "saturday" });
  expect(open).toHaveLength(PLACES.length - closed.length);
  expect(open).not.toEqual(expect.arrayContaining(closed));
  expect((await names({ open_now: true })).length).toBeLessThan(open.length); // some open only in the evening
});

test("every place's hours come with the week they are from, and that it may have a holiday", async () => {
  for (const { in_words } of (await use("find_places", { open_on: "saturday" })).places) {
    expect(in_words.hours).toMatch(/for the week from 2026-12-\d\d, so they may be holiday hours/);
  }
});

test.each([
  ["a station needs no question to OneMap", "telok ayer mrt", "Telok Ayer", 0],
  ["a location is used as it is", "1.33, 103.92", "1.33, 103.92", 0],
  ["an address is searched for", "1 Bedok Road", "1 Bedok Road Singapore 469000", 1],
])("%s", async (_, start, name, searches) => {
  onemap.search.mockResolvedValue([{ name: "1 Bedok Road Singapore 469000", lat: 1.33, lon: 103.92 }]);
  const said = await use("find_places", { start, limit: 1 });
  expect(said.start).toBe(name);
  expect(said).not.toHaveProperty("start_could_also_be");
  expect(onemap.search).toHaveBeenCalledTimes(searches);
});

test("if several addresses match, says which was used and what else it could be", async () => {
  onemap.search.mockResolvedValue([
    { name: "1 Bedok Road", lat: 1.33, lon: 103.92 },
    { name: "1 Bedok Lane", lat: 1.34, lon: 103.92 },
  ]);
  expect(await use("find_places", { start: "bedok r" })).toMatchObject({
    start: "1 Bedok Road",
    start_could_also_be: ["1 Bedok Lane"],
  });
  expect((await use("find_places", { start: "1 bedok lane" })).start).toBe("1 Bedok Lane"); // asking again works
});

test("without OneMap, times are rough estimates, and an address is refused with what to do instead", async () => {
  onemap.waysToStations.mockRejectedValue(new Error("OWNER-SECRET"));
  const said = await use("find_places", { start: "1.33,103.92" });
  expect(said.places[0].travel.rough_estimate).toBe(true);
  onemap.search.mockRejectedValue(new Error("OWNER-SECRET"));
  const { refused } = await use("find_places", { start: "1 Bedok Road" });
  expect(refused).toMatch(/Use an MRT station/);
  expect(JSON.stringify([said, refused])).not.toContain("OWNER");
});

test.each([
  ["nowhere at all", /No address found/],
  ["telok aye", /Telok Ayer/], // nearly a station
  ["51.5,-0.1", /outside Singapore/],
])("a start of %j is refused", async (start, words) => {
  expect((await use("find_places", { start })).refused).toMatch(words);
});

test("a start with no way to any station is outside Singapore", async () => {
  onemap.waysToStations.mockResolvedValue([]);
  expect((await use("find_places", { start: "1.4637,103.765" })).refused).toMatch(/outside Singapore/);
});

test.each([
  [{ spend_under: 15 }, /spend_under/],
  [{ spend_under: "20" }, /spend_under/],
  [{ open_on: "sat" }, /open_on/],
  [{ cuisines: ["Klingon"] }, /cuisines/],
  [{ aircon: ["Partial"] }, /aircon/],
  [{ open_on_saturday: true }, /open_on_saturday/], // never ignored, or the answer would be wrong
  [{ limit: 1000 }, /limit/],
  [{ start: "x".repeat(101) }, /start/],
  [{ search: "" }, /search/],
])("find_places refuses %j and names what is wrong", async (args, words) => {
  expect((await use("find_places", args)).refused).toMatch(words);
});

test("get_place gives a place as published, in words too, and refuses an ID it does not know", async () => {
  for (const { date_night, ...rest } of PLACES) {
    const { place, in_words } = await use("get_place", { id: rest.id });
    expect(place).toEqual(date_night ? { ...rest, date_night } : rest); // no tag is left out, not given as null
    expect(Object.values(in_words).every(Boolean)).toBe(true);
  }
  expect((await use("get_place", { id: "nowhere" })).refused).toMatch(/find_places/);
});

/** What `in_words` says about a place with these changes. */
async function said(changes: Partial<Place>) {
  const changed = { ...PLACES[0]!, ...changes };
  return (await use("get_place", { id: changed.id }, connector([changed], table, onemap))).in_words;
}

test("unknown things say Unknown, and never no", async () => {
  const unknown = { spend: null, reviews_plus: null, aircon: null, cdc_vouchers: null, hours: null, menu: null };
  expect(await said({ ...unknown, peak_times: null })).toEqual({
    spend: "Unknown", reviews_plus: "Unknown", aircon: "Unknown", cdc_vouchers: "Unknown", hours: "Unknown",
    menu: "Unknown", peak_times: "Unknown. That does not mean the place is quiet.",
  });
});

test("answers say what they are based on", async () => {
  const words = await said({
    spend: {
      band: "$10–20", estimated: true, source: "From Google, charges unknown", may_have_changed: true, updated: "2026-12-22",
    },
    reviews_plus: { ...PLACES[0]!.reviews_plus!, rating: null, counted: 12, freebies_for_reviews: true },
    aircon: { answer: "No", review_count: 1, photo_count: 0, source: "Usual for its hawker centre", updated: "2026-12-24" },
    cdc_vouchers: { answer: "Not found on official list", review_count: 0, date: "2026-12-24" },
    peak_times: { busiest: ["Fri, lunch (12–2 pm)"], queue_mealtimes: [], updated: "2026-12-22" },
  });
  expect(words.spend).toBe(
    "$10–20 est. for one person. From Google, charges unknown. " +
      "It may not include a drink, service charge or GST. Prices may have changed.",
  );
  expect(words.reviews_plus).toMatch(/^Not enough data: only 12 reviews count\. Freebies for reviews/);
  expect(words.aircon).toMatch(/^No\. Usual for its hawker centre\. .* do not settle it\.$/);
  expect(words.cdc_vouchers).toMatch(/^Not found on official list \(2026-12-24\)\. It may still take them\./);
  expect(words.peak_times).toMatch(/12–2 pm.*never live/);
});

test("an error of its own is not described", async () => {
  const broken = connector([{ ...PLACES[0]!, id: "x", hours: 5 as unknown as null }], table, onemap);
  const { refused } = await use("find_places", { open_on: "monday" }, broken);
  expect(refused).toBe("Something went wrong here. Try again later.");
});

test("allows 60 requests a minute from each client", async () => {
  vi.useFakeTimers({ now: SATURDAY_NOON });
  const from = (ip: string) => answer(ask("tools/list", {}, { "CF-Connecting-IP": ip }));
  for (let request = 1; request <= 60; request++) expect((await from("192.0.2.1")).status).toBe(200);
  const refused = await from("192.0.2.1");
  expect(refused.status).toBe(429);
  expect((await refused.json()).error.message).toMatch(/60 a minute/);
  expect((await from("192.0.2.2")).status).toBe(200);
  vi.advanceTimersByTime(60_000);
  expect((await from("192.0.2.1")).status).toBe(200);
  vi.useRealTimers();
});

test("one request cannot hold many, which would get around the limit", async () => {
  const call = (id: number) => ({ jsonrpc: "2.0", id, method: "tools/call", params: { name: "get_place", arguments: { id: "x" } } });
  expect((await answer(post([call(1), call(2), call(3)]))).status).toBe(400);
});

test("refuses other websites, but not assistants, which name no site", async () => {
  const from = (origin: string) => answer(ask("tools/list", {}, { Origin: origin }));
  expect((await from("https://evil.example")).status).toBe(403);
  expect((await from("https://app.example")).status).toBe(200);
  expect((await from("https://claude.ai")).status).toBe(200);
});

test.each([
  ["not JSON", post("{"), 400],
  ["not MCP", post({ hello: 1 }), 400],
  ["very long", post({ jsonrpc: "2.0", id: 1, method: "tools/list", params: { x: "x".repeat(20_000) } }), 413],
  ["for something else", ask("resources/list"), 404],
  ["not a POST", new Request("https://app.example/mcp"), 405],
])("a request that is %s is refused", async (_, request, status) => {
  const response = await answer(request);
  expect(response.status).toBe(status);
  expect((await response.json()).error.message).toEqual(expect.any(String));
});
