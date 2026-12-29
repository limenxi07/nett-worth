// A request limit that any server function can use. It is kept in memory, so it is not exact:
// Cloudflare runs copies of a function in many locations, each with a count of its own, and a copy
// that restarts begins again. shared-limit.ts is strict, and uses this if the shared count does not answer.

/** Allows `most` requests from each client in any `within` milliseconds. Says whether one more may go ahead. */
export function limiter(most: number, within: number): (client: string, now?: number) => boolean {
  const requests = new Map<string, number[]>(); // when each client's recent requests were
  return (client, now = Date.now()) => {
    // Each request forgets the old ones, so that addresses are not kept once they have no use.
    for (const [one, times] of requests) {
      const recent = times.filter((time) => time > now - within);
      if (recent.length) requests.set(one, recent);
      else requests.delete(one);
    }
    const mine = requests.get(client) ?? [];
    if (mine.length >= most) return false;
    requests.set(client, [...mine, now]);
    return true;
  };
}

/** Who is asking: their IP address, as Cloudflare gives it. Use it only with a limiter: never log it,
 * store it or send it on. A connection with IPv6 has a huge number of addresses that share their
 * first 4 groups, so only those count. */
export function clientOf(request: Request): string {
  const address = request.headers.get("CF-Connecting-IP") ?? "";
  if (!address.includes(":")) return address;
  const [start = [], end = []] = address.split("::").map((part) => part.split(":").filter(Boolean));
  const zeros = Array<string>(8 - start.length - end.length).fill("0"); // what "::" stands for
  return [...start, ...zeros, ...end].slice(0, 4).join(":");
}
