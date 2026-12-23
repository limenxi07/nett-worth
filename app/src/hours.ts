import { DAYS, type Day, type Hours, type Times } from "./places";

const DAY_MINUTES = 24 * 60;
const SINGAPORE_OFFSET_MS = 8 * 60 * 60 * 1000; // Singapore has no daylight saving time

/** Whether the place is open, in Singapore time whatever the phone's own time zone. */
export function isOpen(hours: Hours, now: Date): boolean {
  const { day, minutes } = singaporeTime(now);
  const yesterday = (day + 6) % 7;
  return (
    hours[DAYS[day]!].some((times) => covers(times, minutes)) ||
    // Yesterday's hours may run past midnight. To them, 1 am today is 25 hours in.
    hours[DAYS[yesterday]!].some((times) => covers(times, minutes + DAY_MINUTES))
  );
}

/** Today in Singapore. */
export function today(now: Date): Day {
  return DAYS[singaporeTime(now).day]!;
}

/** ["08:30", "20:00"] becomes "8:30 am – 8 pm". */
export function formatTimes([opens, closes]: Times): string {
  if (opens === "00:00" && closes === "24:00") return "Open 24 hours";
  return `${format(opens)} – ${format(closes)}`;
}

function singaporeTime(now: Date): { day: number; minutes: number } {
  const there = new Date(now.getTime() + SINGAPORE_OFFSET_MS); // read below as if it were UTC
  return {
    day: (there.getUTCDay() + 6) % 7, // 0 is Monday
    minutes: there.getUTCHours() * 60 + there.getUTCMinutes(),
  };
}

/** `minute` counts from the start of the day these times belong to, so it can pass 24 hours. */
function covers([opens, closes]: Times, minute: number): boolean {
  const start = toMinutes(opens);
  const end = toMinutes(closes);
  return start <= minute && minute < (end > start ? end : end + DAY_MINUTES);
}

function toMinutes(time: string): number {
  const [hour, minute] = time.split(":").map(Number);
  return hour! * 60 + minute!;
}

function format(time: string): string {
  const [hour, minute] = time.split(":");
  const number = Number(hour);
  const half = number % 24 < 12 ? "am" : "pm";
  return `${number % 12 || 12}${minute === "00" ? "" : `:${minute}`} ${half}`;
}
