// Cloudflare runs this at /api/start. The file's place sets its address.
import table from "../../public/data/stations.json";
import { answer, connect, type OneMap, type Secrets } from "../../server/start";

let onemap: OneMap | undefined; // kept between requests, so that it need not sign in each time

export function onRequestPost({ request, env }: { request: Request; env: Secrets }): Promise<Response> {
  onemap ??= connect(env, table.stations);
  return answer(request, onemap);
}
