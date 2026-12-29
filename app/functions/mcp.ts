// Cloudflare runs this at /mcp. The file's place sets its address.
import published from "../public/data/places.json";
import table from "../public/data/stations.json";
import { connector } from "../server/mcp";
import { connect, type Secrets } from "../server/start";
import type { Place } from "../src/places";

let answer: ReturnType<typeof connector> | undefined; // kept between requests, because it counts them

export function onRequest({ request, env }: { request: Request; env: Secrets }): Promise<Response> {
  // TypeScript reads "monday": [["08:30", "20:00"]] as lists of any length. The build checks the real shape.
  answer ??= connector(published.places as unknown as Place[], table, connect(env, table.stations));
  return answer(request);
}
