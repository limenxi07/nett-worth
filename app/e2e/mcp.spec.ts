// The MCP connector must find the same places as the app, in the same order (spec, story 12). This
// filters the real app, on the published data, and asks the connector the same.
import { expect, type Page, test } from "@playwright/test";
import published from "../public/data/places.json" with { type: "json" };
import table from "../public/data/stations.json" with { type: "json" };
import { connector } from "../server/mcp";
import type { Place } from "../src/places";

const PLACES = published.places as unknown as Place[];
const SATURDAY_NOON = new Date("2026-12-26T12:00:00+08:00");
const HOME = { name: "1 Bedok Road Singapore 469000", lat: 1.33, lon: 103.92 };
const TO_BEDOK = [{ name: "Bedok", minutes: 7, by: "public transport" as const }];

interface Asked {
  start?: string;
  search?: string;
  cuisines?: string[];
  place_types?: string[];
  spend_under?: number;
  max_minutes?: number;
  min_rating?: number;
  aircon?: string[];
  cdc_vouchers?: true;
  date_night?: true;
  open_now?: true;
  sort?: "rating" | "price";
}

const COMBINATIONS: Asked[] = [
  {},
  { sort: "rating" },
  { sort: "price" },
  { start: "Telok Ayer" },
  { start: "Bedok", sort: "price" },
  { start: HOME.name },
  { start: HOME.name, max_minutes: 45, sort: "rating" },
  { search: "chicken rice" },
  { search: "coffee", sort: "price" },
  { cuisines: ["Coffee", "Italian"] },
  { cuisines: ["Japanese"], sort: "rating" },
  { place_types: ["Hawker", "Cafe"], min_rating: 4 },
  { spend_under: 20, sort: "rating" },
  { spend_under: 30, place_types: ["Restaurant", "Cafe"] },
  { start: "Telok Ayer", aircon: ["Yes"], spend_under: 20 },
  { aircon: ["Yes", "No"], max_minutes: 10 },
  { cdc_vouchers: true },
  { date_night: true, aircon: ["No"] },
  { open_now: true, min_rating: 4.5, sort: "price" },
  { start: "Chinatown", open_now: true, aircon: ["Yes"], place_types: ["Cafe", "Restaurant"], sort: "rating" },
];

async function askConnector(asked: Asked): Promise<{ names: string[]; unknown: number }> {
  const onemap = { search: async () => [HOME], waysToStations: async () => TO_BEDOK };
  const params = { name: "find_places", arguments: { ...asked, limit: 50 } };
  const request = new Request("https://app.example/mcp", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params }),
  });
  const response = await connector(PLACES, table, onemap, () => SATURDAY_NOON)(request);
  const { result } = JSON.parse(/^data: (.*)$/m.exec(await response.text())![1]!);
  const found = JSON.parse(result.content[0].text);
  return { names: found.places.map((place: Place) => place.name), unknown: found.left_out_because_unknown };
}

async function askApp(page: Page, asked: Asked): Promise<void> {
  const dialog = page.getByRole("dialog");
  if (asked.start) {
    await page.getByRole("button", { name: /^From/ }).tap();
    await dialog.getByLabel("Station, address or postal code").fill(asked.start);
    await dialog.getByRole("button", { name: "Search" }).tap();
    await expect(dialog).toBeHidden();
  }
  if (asked.search) await page.getByRole("searchbox", { name: "Search for a place or dish" }).fill(asked.search);
  if (asked.sort) await page.getByLabel("Sort by").selectOption(asked.sort);
  await page.getByRole("button", { name: /^Filters/ }).tap();
  const { cuisines = [], place_types = [], aircon = [] } = asked;
  for (const choice of [...cuisines, ...place_types, ...aircon]) await dialog.getByLabel(choice, { exact: true }).check();
  if (asked.cdc_vouchers) await dialog.getByLabel("CDC vouchers").check();
  if (asked.date_night) await dialog.getByLabel("Date night").check();
  if (asked.open_now) await dialog.getByLabel("Open now").check();
  if (asked.spend_under) await dialog.getByLabel("Highest typical spend").selectOption(String(asked.spend_under));
  if (asked.max_minutes) await dialog.getByLabel("Longest travel time").selectOption(String(asked.max_minutes));
  if (asked.min_rating) await dialog.getByLabel("Lowest Reviews+").selectOption(String(asked.min_rating));
  await dialog.getByRole("button", { name: "Done" }).tap();
}

for (const asked of COMBINATIONS) {
  test(`the MCP connector finds the same places in the same order as the app: ${JSON.stringify(asked)}`, async ({ page }) => {
    await page.clock.install({ time: SATURDAY_NOON });
    await page.route("https://www.onemap.gov.sg/**", (route) => route.abort()); // the map's pictures
    await page.route("**/api/start", (route) =>
      route.fulfill({ json: "search" in route.request().postDataJSON() ? { places: [HOME] } : { stations: TO_BEDOK } }),
    );
    await page.goto("/");
    await askApp(page, asked);
    const { names, unknown } = await askConnector(asked);
    await expect(page.getByRole("main").getByRole("listitem").locator(".name")).toHaveText(names);
    const hidden = page.locator(".note").filter({ hasText: "hidden, because something you filter by is unknown" });
    if (unknown) await expect(hidden.first()).toContainText(`${unknown} more`);
    else await expect(hidden).toHaveCount(0);
  });
}
