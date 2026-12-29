// Counts one client's requests to one server function, for the whole world. Cloudflare runs many copies
// of the server functions, but only ever one Counter for each name (a "Durable Object"), so nobody gets
// more by opening more connections. It is a Worker of its own, because Pages cannot hold one.
// app/server/shared-limit.ts asks it. It has no address on the internet.

/** The part of Cloudflare's storage that this uses. Each Counter has its own. */
interface Storage {
  get<T>(key: string): Promise<T | undefined>;
  put(key: string, value: unknown): Promise<void>;
  deleteAll(): Promise<void>;
  getAlarm(): Promise<number | null>;
  setAlarm(time: number): Promise<void>;
}

/** When the recent requests were, and when the last of them stops counting. Never who made them. */
interface Kept {
  times: number[];
  until: number;
}

// Cloudflare needs one of these to start a Worker, but nothing can reach it.
export default { fetch: () => new Response(null, { status: 404 }) };

export class Counter {
  private storage: Storage;

  constructor(state: { storage: Storage }) {
    this.storage = state.storage;
  }

  /** Whether one more request may go ahead, if `most` may in any `within` milliseconds. While it reads and
   * writes its storage, Cloudflare holds back other requests, so two can never both be the 60th. */
  async fetch(request: Request): Promise<Response> {
    const { most, within } = (await request.json()) as { most: number; within: number };
    const now = Date.now();
    const kept = await this.storage.get<Kept>("kept");
    const recent = (kept?.times ?? []).filter((time) => time > now - within);
    if (recent.length >= most) return Response.json(false);
    await this.storage.put("kept", { times: [...recent, now], until: now + within } satisfies Kept);
    if ((await this.storage.getAlarm()) === null) await this.storage.setAlarm(now + within);
    return Response.json(true);
  }

  /** Cloudflare calls this at the time set above. It deletes the count, or waits if some of it still matters. */
  async alarm(): Promise<void> {
    const kept = await this.storage.get<Kept>("kept");
    if (kept && kept.until > Date.now()) await this.storage.setAlarm(kept.until);
    else await this.storage.deleteAll();
  }
}
