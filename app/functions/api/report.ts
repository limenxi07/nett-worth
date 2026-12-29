// Cloudflare runs this at /api/report. The file's place sets its address.
import published from "../../public/data/places.json";
import { reporter, type Settings } from "../../server/report";

let report: ReturnType<typeof reporter> | undefined; // kept between requests, because it counts them

export function onRequestPost({ request, env }: { request: Request; env: Settings }): Promise<Response> {
  report ??= reporter(env, published.places);
  return report(request);
}
