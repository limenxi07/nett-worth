// Seam: the function Cloudflare runs at /api/start.
import { expect, test } from "vitest";
import { onRequestPost } from "../functions/api/start";

test("/api/start allows 60 requests a minute from each client", async () => {
  const env = { ONEMAP_EMAIL: "", ONEMAP_PASSWORD: "" };
  const from = async (ip: string) => {
    const headers = { "CF-Connecting-IP": ip };
    const request = new Request("https://app.example/api/start", { method: "POST", headers, body: "{}" });
    return (await onRequestPost({ request, env })).status;
  };
  for (let request = 1; request <= 60; request++) expect(await from("192.0.2.1")).toBe(400); // asks nothing
  expect(await from("192.0.2.1")).toBe(429);
  expect(await from("192.0.2.2")).toBe(400);
});
