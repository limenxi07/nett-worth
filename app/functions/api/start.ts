// Cloudflare runs this at /api/start. The file's place sets its address.
import table from "../../public/data/stations.json";
import { clientOf } from "../../server/limit";
import { type Counters, sharedLimiter } from "../../server/shared-limit";
import { answer, connect, type OneMap, type Secrets } from "../../server/start";

type Env = Secrets & { COUNTERS?: Counters };

let onemap: OneMap | undefined; // kept between requests, so that it need not sign in each time
let allows: ReturnType<typeof sharedLimiter> | undefined;

export async function onRequestPost({ request, env }: { request: Request; env: Env }): Promise<Response> {
  allows ??= sharedLimiter("start", 60, 60_000, env.COUNTERS); // a minute, like the MCP connector
  if (!(await allows(clientOf(request)))) {
    return Response.json({ error: "Too many requests. Try again in a minute." }, { status: 429 });
  }
  onemap ??= connect(env, table.stations);
  return answer(request, onemap);
}
