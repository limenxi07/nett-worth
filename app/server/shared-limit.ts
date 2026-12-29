// A strict request limit, for any server function. Cloudflare runs many copies of a function, so they all
// ask one place, app/limiter, which counts each client's requests for the whole world.

import { limiter } from "./limit";

/** The part of Cloudflare's "Durable Object namespace" that this uses. app/wrangler.jsonc sets it up. */
export interface Counters {
  idFromName(name: string): unknown;
  idFromString(id: string): unknown;
  get(id: any): { fetch(request: Request): Promise<Response> };
}

/** Allows `most` requests from each client in any `within` milliseconds. `use` is what is limited, such as
 * "start", so that each has a count of its own. If the shared count does not answer, or there is none, as in
 * `make app`, this copy counts by itself, which is looser but keeps the site working. */
export function sharedLimiter(
  use: string,
  most: number,
  within: number,
  counters?: Counters,
): (client: string) => Promise<boolean> {
  const allowsAlone = limiter(most, within);
  return async (client) => {
    if (!counters) return allowsAlone(client);
    try {
      // The name has the client's address in it, and Cloudflare would store it with the Counter's alarm.
      // Turned into text and back, the ID is only a scrambled number, so the address is not written down.
      const id = String(counters.idFromName(`${use}:${client}`));
      const counter = counters.get(counters.idFromString(id));
      const asked = new Request("https://limiter/", { method: "POST", body: JSON.stringify({ most, within }) });
      const answer = await counter.fetch(asked);
      if (!answer.ok) throw new Error(`The limiter answered ${answer.status}`);
      return (await answer.json()) === true;
    } catch (error) {
      console.error(String(error)); // never has the client's address
      return allowsAlone(client);
    }
  };
}
