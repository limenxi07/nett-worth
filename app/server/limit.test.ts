// Seam: whether one more request is allowed, and which requests count as one client.
import { expect, test } from "vitest";
import { clientOf, limiter } from "./limit";

const MINUTE = 60_000;

test("allows only so many requests in any stretch of time", () => {
  const allows = limiter(2, MINUTE);
  expect(allows("a", 0)).toBe(true);
  expect(allows("a", 50_000)).toBe(true);
  expect(allows("a", 59_999)).toBe(false);
  expect(allows("a", 60_000)).toBe(true); // the first has passed, and refusals do not count
  expect(allows("a", 70_000)).toBe(false); // so 2 at the end of one minute do not allow 2 more
});

test("counts each client apart", () => {
  const allows = limiter(1, MINUTE);
  expect(allows("a", 0)).toBe(true);
  expect(allows("b", 0)).toBe(true);
  expect(allows("a", 1)).toBe(false);
});

const from = (ip?: string) =>
  clientOf(new Request("https://app.example/", { headers: ip ? { "CF-Connecting-IP": ip } : {} }));

test("one home or phone on IPv6 is one client, whichever of its addresses it uses", () => {
  expect(from("2001:db8:1:2:aaaa::1")).toBe(from("2001:db8:1:2:bbbb:cccc:dddd:eeee"));
  expect(from("2001:db8::1")).toBe(from("2001:db8:0:0:5::"));
  expect(from("2001:db8:1:2::1")).not.toBe(from("2001:db8:1:3::1"));
  expect(from("192.0.2.1")).not.toBe(from("192.0.2.2"));
  expect(from()).toBe(from());
});
