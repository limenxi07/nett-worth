// Sends a report to this app's own server function, which is the only one that talks to GitHub.
import type { Place } from "./places";

/** Characters. The server refuses longer reports. */
export const LONGEST_REPORT = 1000;
const TIMEOUT = 20_000; // milliseconds

/** "unsure" means that no answer came to say it was sent, so it may or may not have been. */
export type Sent = "sent" | "offline" | "not set up" | "too many" | "unsure";

export async function sendReport(place: Place, text: string): Promise<Sent> {
  if (!navigator.onLine) return "offline";
  const giveUp = new AbortController();
  const timer = setTimeout(() => giveUp.abort(), TIMEOUT);
  try {
    const response = await fetch("/api/report", {
      method: "POST",
      body: JSON.stringify({ place: place.id, text }),
      signal: giveUp.signal,
    });
    if (response.status === 503) return "not set up";
    if (response.status === 429) return "too many";
    // Checked in words, because an address that does not exist gives the app's page with status 200.
    return response.ok && (await response.json()).sent === true ? "sent" : "unsure";
  } catch {
    return "unsure";
  } finally {
    clearTimeout(timer);
  }
}
