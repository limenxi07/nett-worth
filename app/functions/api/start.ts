// Cloudflare runs this at /api/start. The file's place sets its address.
import table from "../../public/data/stations.json";
import { clientOf, limiter } from "../../server/limit";
import { answer, connect, type OneMap, type Secrets } from "../../server/start";

let onemap: OneMap | undefined; // kept between requests, so that it need not sign in each time
const allows = limiter(60, 60_000); // a minute, like the MCP connector, which asks OneMap the same things

export async function onRequestPost({ request, env }: { request: Request; env: Secrets }): Promise<Response> {
  if (!allows(clientOf(request))) {
    return Response.json({ error: "Too many requests. Try again in a minute." }, { status: 429 });
  }
  onemap ??= connect(env, table.stations);
  return answer(request, onemap);
}
