// The MCP connector: lets an AI assistant, such as Claude, ask about the places (spec, story 12). MCP
// is a standard way to offer an assistant "tools", which are functions it can call. There are two,
// and both only read the published data.
//
// The rules are the app's own: find.ts finds and sorts, travel.ts works out the journeys, and start.ts
// asks OneMap. This file checks what was asked, and puts the answers in words, so that an assistant
// does not take "Unknown" for "no". MCP's official library handles the messages themselves.

import { createMcpHandler, McpServer, originValidationResponse } from "@modelcontextprotocol/server";
import { z } from "zod";
import schema from "../public/data/schema.json" with { type: "json" }; // Playwright needs the "with"
import { cuisineChoices, findPlaces, type Query, SORTS } from "../src/find";
import {
  type Aircon,
  DAYS,
  type Menu,
  type PeakTimes,
  type Place,
  type ReviewsPlus,
  type Spend,
  type Vouchers,
} from "../src/places";
import { DEFAULT_START } from "../src/start";
import {
  findStations,
  type Journey,
  journey,
  type NamedPoint,
  roughStart,
  type Start,
  startAtStation,
  stationNamed,
  type TravelTable,
} from "../src/travel";
import { clientOf } from "./limit";
import { type Counters, sharedLimiter } from "./shared-limit";
import { isInSingapore, LONGEST_SEARCH, type OneMap } from "./start";

const REQUESTS = 60; // a minute, for each client
const MINUTE = 60_000;
const LARGEST_REQUEST = 16_384; // bytes. Real ones are under 2,000
const MOST_PLACES = 50; // in one answer, because Claude Code refuses very long ones
const OTHER_ADDRESSES = 5;
// Claude asks from Anthropic's computers, not from a web page. These are for if it ever does both.
const CLAUDE = ["claude.ai", "claude.com"];

const FIELDS = schema.properties.places.items.properties; // what schema.json says about each field
const READ_ONLY = { readOnlyHint: true, destructiveHint: false, idempotentHint: true };

/** Something wrong with the question, in words the assistant can act on. Any other error stays private. */
class Refusal extends Error {}

/** Answers MCP requests. Ask for it once, because without `counters` it counts each client's requests itself. */
export function connector(
  places: Place[], // in the order of places.json, which settles exact ties
  table: TravelTable,
  onemap: OneMap,
  now: () => Date = () => new Date(),
  counters?: Counters,
): (request: Request) => Promise<Response> {
  const allows = sharedLimiter("connector", REQUESTS, MINUTE, counters);
  const question = questionAbout(places);

  /** Each request gets a new server, as MCP's library wants. Nothing is kept from one to the next. */
  function server(): McpServer {
    const name = { name: "nett-worth", title: "Nett Worth", version: "1.0.0" };
    const server = new McpServer(name, { instructions: INSTRUCTIONS });
    server.registerTool(
      "find_places",
      {
        title: "Find places to eat",
        description:
          "Finds places to eat and drink in the Singapore CBD by what a meal really costs, aircon, opening hours, " +
          `travel time and more. It covers ${places.length} places, not every place in the CBD, so a place that is ` +
          "missing may still exist. Filters combine: a place must pass all of them. A place is left out if something " +
          "a filter asks about is unknown, and `left_out_because_unknown` counts those. Use get_place for a place's " +
          "menu, dishes to order, peak times and everything else.",
        inputSchema: question,
        annotations: { ...READ_ONLY, openWorldHint: true }, // it can ask OneMap about an address
      },
      (asked) => answered(() => find(asked, places, table, onemap, now())),
    );
    server.registerTool(
      "get_place",
      {
        title: "Get one place",
        description:
          "Gives everything known about one place: its nett menu, typical spend, Reviews+ rating, dishes to order " +
          "and skip, aircon, CDC vouchers, usual peak times (never live), opening hours, address and nearest " +
          "stations. `in_words` says how to read the fields that are easy to get wrong.",
        inputSchema: z.strictObject({
          id: z.string().max(200).describe("The place's `id`, from find_places."),
        }),
        annotations: { ...READ_ONLY, openWorldHint: false },
      },
      ({ id }) => answered(async () => get(id, places)),
    );
    return server;
  }

  const mcp = createMcpHandler(server);
  return async (request) => {
    // Browsers say which site a request comes from, so other sites cannot use their visitors to ask.
    const refused = originValidationResponse(request, [new URL(request.url).hostname, ...CLAUDE]);
    if (refused) return refused;
    if (!(await allows(clientOf(request)))) {
      return refuse(429, `Too many requests. The limit is ${REQUESTS} a minute. Try again in a minute.`);
    }
    if (request.method !== "POST") return mcp.fetch(request); // which refuses it
    const body = await bodyOf(request);
    if (body === null) return refuse(413, `Too long. The limit is ${LARGEST_REQUEST} bytes.`);
    // Old versions of MCP let one request hold a list of many, which would get around the limit.
    if (body.trimStart().startsWith("[")) return refuse(400, "Send one message in each request.");
    return mcp.fetch(new Request(request.url, { method: "POST", headers: request.headers, body }));
  };
}

function refuse(status: number, message: string): Response {
  return Response.json({ jsonrpc: "2.0", id: null, error: { code: -32000, message } }, { status });
}

/** The text of a request, or null if it is too long. It stops reading there, so that a huge one costs nothing. */
async function bodyOf(request: Request): Promise<string | null> {
  const parts: Uint8Array<ArrayBuffer>[] = [];
  let size = 0;
  const reader = request.body?.getReader();
  while (reader) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > LARGEST_REQUEST) {
      await reader.cancel();
      return null;
    }
    parts.push(value);
  }
  return new Blob(parts).text();
}

const INSTRUCTIONS = `Nett Worth shows what a meal in the Singapore CBD really costs. When you answer from it:
- Prices are in Singapore dollars and nett: any service charge and GST are already in them. Keep "est." where it appears.
- Unknown never means no, and neither does null. Say "Unknown" instead of guessing.
- It is a snapshot, not live. Opening hours are for one week and may be holiday hours, so give their date and suggest checking.
- Say what an answer is based on if \`in_words\` does, such as aircon that is only usual for the building.
- The CDC voucher answers use GovTech's list with its permission, not under an open licence, so do not copy them into another dataset.`;

/** What find_places can be asked. A name it does not know is refused, so that a mistyped filter is
 * never ignored without saying so. */
function questionAbout(places: Place[]) {
  const text = z.string().trim().min(1).max(LONGEST_SEARCH);
  return z.strictObject({
    start: text.default(DEFAULT_START).describe(
      "Where the journey starts, for travel time and its sort: an MRT or LRT station, an address, a postal code, " +
        "or a latitude and longitude such as 1.2839,103.8515.",
    ),
    search: text.optional().describe("Words in the name of a place, or of a dish it serves."),
    cuisines: z.array(z.enum(cuisineChoices(places))).max(50).optional().describe(
      "Any of these will do. Coffee, Matcha, Desserts and Drinks (alcohol) are what a place is also known for.",
    ),
    place_types: z.array(z.enum(["Hawker", "Restaurant", "Cafe", "Bar"])).max(4).optional().describe(
      "Any of these will do.",
    ),
    spend_under: z.number().min(10).max(100).multipleOf(10).optional().describe(
      "A typical meal costs one person less than this, nett, in SGD. A multiple of 10, because spend is known in " +
        "bands of $10: 20 finds \"Under $10\" and \"$10–20\".",
    ),
    max_minutes: z.number().int().min(1).max(300).optional().describe(
      "The longest travel time from `start`, in minutes.",
    ),
    min_rating: z.number().min(1).max(5).optional().describe(
      "The lowest Reviews+ rating, in stars. Reviews+ is this app's own, stricter than Google's.",
    ),
    aircon: z.array(z.enum(["Yes", "No"])).max(2).optional().describe(
      "Any of these will do. Yes also finds Partial, where some seats have aircon and some do not.",
    ),
    cdc_vouchers: z.boolean().optional().describe(
      "True finds only places on the official list of those that take CDC vouchers, or that reviews say take them. " +
        "Others may take them too.",
    ),
    date_night: z.boolean().optional().describe(
      "True finds only places with the \"Date night\" tag, which is based on what reviews say. It does not mean " +
        "that others are unsuitable.",
    ),
    open_now: z.boolean().optional().describe("True finds only places that are open now, by their listed hours."),
    open_on: z.enum(DAYS).optional().describe(
      "Finds only places with opening hours on this day. The hours were collected for one week, which can have a " +
        "public holiday, so check `hours` and the date in `in_words.hours`.",
    ),
    sort: z.enum(SORTS).default("travel time").describe(
      "Travel time is shortest first, rating highest first, and price lowest first. Places with no rating or price " +
        "come last.",
    ),
    limit: z.number().int().min(1).max(MOST_PLACES).default(20).describe("The most places to give."),
    skip: z.number().int().min(0).max(10_000).default(0).describe(
      "How many places to leave out from the start of the list, to see the rest of a long one.",
    ),
  });
}
type Question = z.infer<ReturnType<typeof questionAbout>>;

async function find(asked: Question, places: Place[], table: TravelTable, onemap: OneMap, now: Date) {
  const { start, others } = await startFrom(asked.start, table, onemap);
  const journeys = new Map(places.map((place) => [place.id, journey(place, start, table)]));
  const query: Query = {
    search: asked.search ?? "",
    cuisines: asked.cuisines ?? [],
    placeTypes: asked.place_types ?? [],
    spendUnder: asked.spend_under ?? null,
    maxMinutes: asked.max_minutes ?? null,
    minRating: asked.min_rating ?? null,
    aircon: asked.aircon ?? [],
    cdcVouchers: asked.cdc_vouchers ?? false,
    dateNight: asked.date_night ?? false,
    openNow: asked.open_now ?? false,
    openOn: asked.open_on ?? null,
    sort: asked.sort,
  };
  const found = findPlaces(places, journeys, query, now);
  return {
    start: start.name,
    // The app lets people choose. Here the first is used, so the assistant must be able to tell.
    ...(others.length ? { start_could_also_be: others } : {}),
    matching: found.places.length,
    left_out_because_unknown: found.unknown,
    places: found.places
      .slice(asked.skip, asked.skip + asked.limit)
      .map((place) => summary(place, journeys.get(place.id)!)),
    notes: [
      ...(found.unknown
        ? [`${found.unknown} more may match, but something a filter asks about is unknown for them.`]
        : []),
      "Travel times are for a weekday at noon. A rough estimate goes by distance.",
      "A spend with \"est.\" is the higher one, because the menu does not mention charges. The real one may be lower.",
    ],
  };
}

function get(id: string, places: Place[]) {
  const place = places.find((place) => place.id === id);
  if (!place) throw new Refusal("No place has this ID. Use the `id` of a place from find_places.");
  return {
    place: withoutEmptyTag(place),
    in_words: { ...inWords(place), menu: menuInWords(place.menu), peak_times: peakTimesInWords(place.peak_times) },
    notes: [
      `menu.dishes.estimated: ${FIELDS.menu.properties.dishes.items.properties.estimated.description}`,
      `reviews_plus: ${FIELDS.reviews_plus.description}`,
      `order_this: ${FIELDS.reviews_plus.properties.order_this.description}`,
      `maybe_skip: ${FIELDS.reviews_plus.properties.maybe_skip.description}`,
      "Null never means no. A null group, such as spend, is Unknown.",
    ],
  };
}

/** Null means only that a place has no "Date night" tag, which an assistant could take for "unsuitable". */
function withoutEmptyTag({ date_night, ...rest }: Place) {
  return date_night ? { ...rest, date_night } : rest;
}

/** What helps to choose between places. The names are those in places.json, except for the last two. */
function summary(place: Place, { minutes, rough, route }: Journey) {
  const { id, name, place_type, cuisines, categories, date_night, address, hours } = place;
  return {
    ...{ id, name, place_type, cuisines, categories, address, hours },
    ...(date_night ? { date_night } : {}),
    in_words: inWords(place),
    travel: { minutes: minutes || "under 1", rough_estimate: rough, route },
  };
}

function inWords(place: Place) {
  return {
    spend: spendInWords(place.spend),
    reviews_plus: ratingInWords(place.reviews_plus),
    aircon: airconInWords(place.aircon),
    cdc_vouchers: vouchersInWords(place.cdc_vouchers),
    hours: place.hours
      ? `As Google showed them for the week from ${place.basics_updated}, so they may be holiday hours, not the ` +
        "usual ones. A day with an empty list is closed."
      : "Unknown",
  };
}

function spendInWords(spend: Spend | null): string {
  if (!spend?.band) return "Unknown";
  const { band, estimated, source, may_have_changed } = spend;
  return [
    `${band}${estimated ? " est." : ""} for one person.`,
    ...(source ? [`${source}.`] : []),
    ...(source === "From Google, charges unknown" ? ["It may not include a drink, service charge or GST."] : []),
    ...(may_have_changed ? ["Prices may have changed."] : []),
  ].join(" ");
}

function ratingInWords(reviews: ReviewsPlus | null): string {
  if (!reviews) return "Unknown";
  const { rating, counted, oldest, newest, freebies_for_reviews } = reviews;
  const stars = rating === null
    ? `Not enough data: only ${counted} reviews count.`
    : `${rating.toFixed(1)} stars from ${counted} reviews, ${oldest} to ${newest}.`;
  if (!freebies_for_reviews) return stars;
  return `${stars} Freebies for reviews: a review mentions one, and the rating leaves such reviews out.`;
}

function airconInWords(aircon: Aircon | null): string {
  if (!aircon) return "Unknown";
  const answer = aircon.answer === "Partial" ? "Partial: some seats have aircon and some do not." : `${aircon.answer}.`;
  return aircon.source ? `${answer} ${aircon.source}. The place's own reviews and photos do not settle it.` : answer;
}

function vouchersInWords(vouchers: Vouchers | null): string {
  if (!vouchers) return "Unknown";
  const { answer, date } = vouchers;
  const said = date ? `${answer} (${date}).` : `${answer}.`;
  if (answer !== "Not found on official list") return said;
  return `${said} It may still take them. Look for a CDC Vouchers sticker, or ask.`;
}

function menuInWords(menu: Menu | null): string {
  if (!menu) return "Unknown";
  if (menu.dishes.length) return "Every price is nett, in SGD. AI read the menu, which may be old or have more dishes.";
  return menu.website ? "The menu is on the website, but could not be read." : "No menu found.";
}

function peakTimesInWords(peak: PeakTimes | null): string {
  const usual = [
    ...(peak?.busiest.length ? [`Usually busiest: ${peak.busiest.join("; ")}.`] : []),
    ...(peak?.queue_mealtimes.length ? [`Reviews mention queues at: ${peak.queue_mealtimes.join(", ")}.`] : []),
  ];
  if (!usual.length) return "Unknown. That does not mean the place is quiet.";
  return `${usual.join(" ")} These are usual times, never live, so they cannot say how busy it is now.`;
}

/** The starting point, and other addresses that match what was asked. */
async function startFrom(
  asked: string,
  table: TravelTable,
  onemap: OneMap,
): Promise<{ start: Start; others: string[] }> {
  const station = stationNamed(asked, table.stations);
  if (station) return { start: startAtStation(station), others: [] };

  const [, lat, lon] = /^(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)$/.exec(asked) ?? [];
  const found = lat && lon ? [{ name: asked, lat: Number(lat), lon: Number(lon) }] : await addresses(asked, onemap);
  const point = found.find(({ name }) => name.toLowerCase() === asked.toLowerCase()) ?? found[0];
  if (!point) {
    const near = findStations(asked, table.stations).map(({ name }) => name);
    const hint = near.length ? ` Or did you mean one of these stations: ${near.join(", ")}?` : "";
    throw new Refusal(`No address found for \`start\`. Try a postal code or an MRT station.${hint}`);
  }
  const others = found.filter((one) => one !== point).slice(0, OTHER_ADDRESSES);
  return { start: await startAt(point, table, onemap), others: others.map(({ name }) => name) };
}

async function addresses(asked: string, onemap: OneMap): Promise<NamedPoint[]> {
  try {
    return await onemap.search(asked);
  } catch (error) {
    console.error(String(error)); // never has the account, or what was asked
    throw new Refusal("Address search is not working now. Use an MRT station as `start`, or a latitude and longitude.");
  }
}

/** Without OneMap, the times to the stations are estimated and marked as rough, as in the app. */
async function startAt({ name, lat, lon }: NamedPoint, table: TravelTable, onemap: OneMap): Promise<Start> {
  const outside = new Refusal("`start` seems to be outside Singapore.");
  if (!isInSingapore({ lat, lon })) throw outside;
  const stations = await onemap.waysToStations({ lat, lon }).catch((error: unknown) => {
    console.error(String(error));
    return null;
  });
  if (!stations) return roughStart(name, { lat, lon }, table);
  if (!stations.length) throw outside;
  return { name, lat, lon, stations, rough: false };
}

/** What a tool gives back. Only a Refusal's own words are given for an error. */
async function answered(work: () => Promise<object>) {
  try {
    return { content: [{ type: "text" as const, text: JSON.stringify(await work()) }] };
  } catch (error) {
    if (!(error instanceof Refusal)) console.error(error);
    const text = error instanceof Refusal ? error.message : "Something went wrong here. Try again later.";
    return { content: [{ type: "text" as const, text }], isError: true };
  }
}
