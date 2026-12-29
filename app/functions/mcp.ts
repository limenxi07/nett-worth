// Cloudflare runs this at /mcp. The file's place sets its address.
import published from "../public/data/places.json";
import table from "../public/data/stations.json";
import { connector } from "../server/mcp";
import type { Counters } from "../server/shared-limit";
import { connect, type Secrets } from "../server/start";
import type { Place } from "../src/places";

let answer: ReturnType<typeof connector> | undefined; // kept between requests, so that it is set up only once

export function onRequest({ request, env }: { request: Request; env: Secrets & { COUNTERS?: Counters } }) {
  // TypeScript reads "monday": [["08:30", "20:00"]] as lists of any length. The build checks the real shape.
  const places = published.places as unknown as Place[];
  answer ??= connector(places, table, connect(env, table.stations), () => new Date(), env.COUNTERS);
  return answer(request);
}
