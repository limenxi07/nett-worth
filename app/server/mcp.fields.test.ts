// `npm run build` runs this file, so the build fails if a tool of the MCP connector returns an Internal
// field, or one that nobody has listed (spec 6.14 and 8.2).
//
// schema.json describes exactly the Shown fields: `nettworth/public_fields.py` fails the build if it
// has any other. So a tool may return only the fields in it, and the few below that the connector adds.
import { expect, test } from "vitest";
import published from "../public/data/places.json";
import schema from "../public/data/schema.json";
import table from "../public/data/stations.json";
import type { Place } from "../src/places";
import { connector } from "./mcp";

/** In words, how to get there, and what was found. They have no field of a place's own data. */
const ADDED = [
  "start", "start_could_also_be", "matching", "left_out_because_unknown", "notes",
  "travel.minutes", "travel.rough_estimate", "travel.route",
  ...["spend", "reviews_plus", "aircon", "cdc_vouchers", "hours", "menu", "peak_times"].map((one) => `in_words.${one}`),
];

/** The path of every field in the schema, such as "menu.dishes.name". */
function described(kind: any, path = ""): string[] {
  if (kind.properties) {
    return Object.entries(kind.properties).flatMap(([name, inside]) => described(inside, join(path, name)));
  }
  return kind.items ? described(kind.items, path) : [path];
}

/** The path of every value in an answer. An empty group, such as unknown hours, has nothing in it. */
function fieldsOf(value: unknown, path = ""): string[] {
  if (Array.isArray(value)) return value.flatMap((one) => fieldsOf(one, path));
  if (value === null || typeof value !== "object") return [path];
  return Object.entries(value).flatMap(([name, inside]) => fieldsOf(inside, join(path, name)));
}
const join = (path: string, name: string) => (path ? `${path}.${name}` : name);

const SHOWN = described(schema.properties.places.items);
const GROUPS = new Set(SHOWN.flatMap((field) => field.split(".").map((_, end, names) => names.slice(0, end).join("."))));

/** The fields of an answer that must not be there. */
function notPublic(answer: object): string[] {
  const allowed = new Set([...SHOWN, ...GROUPS, ...ADDED]);
  const fields = new Set(fieldsOf(answer).map((field) => field.replace(/^places?\./, "")));
  return [...fields].filter((field) => !allowed.has(field));
}

/** What both tools return about these places: every one of them, in full. */
async function everyAnswer(places: Place[]): Promise<object[]> {
  const onemap = { search: async () => [], waysToStations: async () => [] };
  const use = async (name: string, args: object): Promise<any> => {
    const body = { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: args } };
    const headers = { "Content-Type": "application/json", Accept: "application/json, text/event-stream" };
    const request = new Request("https://app.example/mcp", { method: "POST", headers, body: JSON.stringify(body) });
    const data = /^data: (.*)$/m.exec(await (await connector(places, table, onemap)(request)).text())![1]!;
    const { result } = JSON.parse(data);
    expect(result.isError).toBeFalsy();
    return JSON.parse(result.content[0].text);
  };
  const lists = [];
  for (let skip = 0; skip < places.length; skip += 50) lists.push(await use("find_places", { limit: 50, skip }));
  expect(lists.flatMap((list) => list.places)).toHaveLength(places.length);
  return [...lists, ...(await Promise.all(places.map(({ id }) => use("get_place", { id }))))];
}

const PLACES = published.places as unknown as Place[];

test("no tool of the MCP connector returns an Internal field, or one that nobody has listed", async () => {
  expect((await everyAnswer(PLACES)).flatMap(notPublic)).toEqual([]);
});

test("an Internal field in either tool's answer would be noticed", async () => {
  const [place] = structuredClone(PLACES) as any[];
  place.exclusion_tallies = { blank: 3 };
  place.spend.exact_spend = 12.34;
  place.menu.dishes[0].printed_price = 10;
  place.hours.internal = "x"; // find_places gives the hours as they are
  const [found, got] = await everyAnswer([place]);
  expect(notPublic(found!)).toEqual(["hours.internal"]);
  expect(notPublic(got!).sort()).toEqual([
    "exclusion_tallies.blank", "hours.internal", "menu.dishes.printed_price", "spend.exact_spend",
  ]);
});
