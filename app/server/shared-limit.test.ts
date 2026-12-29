import { createHash } from "node:crypto";
import { expect, test, vi } from "vitest";
import { Counter } from "../limiter/index";
import { type Counters, sharedLimiter } from "./shared-limit";

const MINUTE = 60_000;

/** Stands in for Cloudflare, which keeps one Counter for each name and gives each its own storage. */
function cloudflare() {
  const made = new Map<string, { counter: Counter; kept: Map<string, unknown>; alarm: number | null }>();
  const names: (string | undefined)[] = []; // what Cloudflare would store
  const counters: Counters = {
    idFromName: (name) => ({ name, toString: () => scrambled(name) }),
    idFromString: (id) => id,
    get: (id) => {
      names.push((id as { name?: string }).name);
      if (!made.has(id as string)) {
        const one = { kept: new Map<string, unknown>(), alarm: null as number | null, counter: null as unknown as Counter };
        one.counter = new Counter({
          storage: {
            get: async <T>(key: string) => one.kept.get(key) as T | undefined,
            put: async (key: string, value: unknown) => void one.kept.set(key, value),
            deleteAll: async () => one.kept.clear(),
            getAlarm: async () => one.alarm,
            setAlarm: async (time: number) => void (one.alarm = time),
          },
        });
        made.set(id as string, one);
      }
      return { fetch: (request) => made.get(id as string)!.counter.fetch(request) };
    },
  };
  return { counters, made, names };
}

const scrambled = (name: string) => createHash("sha256").update(name).digest("hex");

test("copies of a function share one count", async () => {
  const { counters } = cloudflare();
  const copies = Array.from({ length: 5 }, () => sharedLimiter("start", 60, MINUTE, counters));
  let allowed = 0;
  for (let request = 0; request < 400; request++) if (await copies[request % 5]!("192.0.2.1")) allowed++;
  expect(allowed).toBe(60);
});

test("each client and each use has a count of its own", async () => {
  const { counters } = cloudflare();
  const start = sharedLimiter("start", 1, MINUTE, counters);
  expect(await start("192.0.2.1")).toBe(true);
  expect(await start("192.0.2.1")).toBe(false);
  expect(await start("192.0.2.2")).toBe(true);
  expect(await sharedLimiter("connector", 1, MINUTE, counters)("192.0.2.1")).toBe(true);
});

test("a client may ask again once its old requests are over a minute old", async () => {
  vi.useFakeTimers({ now: 0 });
  try {
    const { counters } = cloudflare();
    const copies = [sharedLimiter("start", 2, MINUTE, counters), sharedLimiter("start", 2, MINUTE, counters)];
    expect(await copies[0]!("192.0.2.1")).toBe(true); // at 0
    vi.setSystemTime(30_000);
    expect(await copies[1]!("192.0.2.1")).toBe(true); // at 30 seconds
    expect(await copies[0]!("192.0.2.1")).toBe(false);
    vi.setSystemTime(60_001);
    expect(await copies[0]!("192.0.2.1")).toBe(true); // the first is forgotten, the second is not
    expect(await copies[1]!("192.0.2.1")).toBe(false);
  } finally {
    vi.useRealTimers();
  }
});

test("a count is deleted once nothing in it matters, and not before", async () => {
  vi.useFakeTimers({ now: 0 });
  try {
    const { counters, made } = cloudflare();
    const allows = sharedLimiter("start", 60, MINUTE, counters);
    await allows("192.0.2.1");
    vi.setSystemTime(30_000);
    await allows("192.0.2.1");
    const [one] = [...made.values()];
    expect(one!.alarm).toBe(60_000);
    vi.setSystemTime(60_000);
    await one!.counter.alarm(); // the request at 30 seconds still counts
    expect(one!.kept.size).toBe(1);
    expect(one!.alarm).toBe(90_000);
    vi.setSystemTime(90_000);
    await one!.counter.alarm();
    expect(one!.kept.size).toBe(0);
  } finally {
    vi.useRealTimers();
  }
});

test("without the shared count, each copy still counts by itself", async () => {
  const quiet = vi.spyOn(console, "error").mockImplementation(() => {});
  const broken: Counters = { ...cloudflare().counters, get: () => ({ fetch: async () => { throw new Error("down"); } }) };
  const full: Counters = { ...cloudflare().counters, get: () => ({ fetch: async () => new Response("no", { status: 500 }) }) };
  for (const counters of [undefined, broken, full]) {
    const allows = sharedLimiter("start", 2, MINUTE, counters);
    expect([await allows("a"), await allows("a"), await allows("a")]).toEqual([true, true, false]);
  }
  quiet.mockRestore();
});

test("Cloudflare is not given the client's address to store", async () => {
  const { counters, made, names } = cloudflare();
  await sharedLimiter("start", 60, MINUTE, counters)("192.0.2.1");
  expect(names).toEqual([undefined]);
  const stored = JSON.stringify([...made].map(([id, { kept }]) => [id, [...kept]]));
  expect(stored).not.toContain("192.0.2.1");
});
