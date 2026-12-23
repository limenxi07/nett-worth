import { expect, test } from "vitest";
import { formatTimes, isOpen, today } from "./hours";
import type { Hours } from "./places";

const CLOSED: Hours = {
  monday: [],
  tuesday: [],
  wednesday: [],
  thursday: [],
  friday: [],
  saturday: [],
  sunday: [],
};

/** A moment in Singapore. 21 December 2026 is a Monday, and the 27th is a Sunday. */
const at = (day: number, time: string) => new Date(`2026-12-${day}T${time}:00+08:00`);

test("open from the opening time until just before the closing time", () => {
  const hours: Hours = { ...CLOSED, monday: [["09:00", "17:00"]] };
  expect(isOpen(hours, at(21, "08:59"))).toBe(false);
  expect(isOpen(hours, at(21, "09:00"))).toBe(true);
  expect(isOpen(hours, at(21, "16:59"))).toBe(true);
  expect(isOpen(hours, at(21, "17:00"))).toBe(false);
  expect(isOpen(hours, at(22, "12:00"))).toBe(false);
});

test("closed between lunch and dinner", () => {
  const hours: Hours = {
    ...CLOSED,
    monday: [
      ["12:00", "14:30"],
      ["17:30", "23:00"],
    ],
  };
  expect(isOpen(hours, at(21, "13:00"))).toBe(true);
  expect(isOpen(hours, at(21, "16:00"))).toBe(false);
  expect(isOpen(hours, at(21, "20:00"))).toBe(true);
});

test("hours past midnight carry on into the next day only", () => {
  const hours: Hours = { ...CLOSED, monday: [["18:00", "02:00"]] };
  expect(isOpen(hours, at(21, "01:00"))).toBe(false); // the morning before
  expect(isOpen(hours, at(21, "23:30"))).toBe(true);
  expect(isOpen(hours, at(22, "01:59"))).toBe(true);
  expect(isOpen(hours, at(22, "02:00"))).toBe(false);
  expect(isOpen(hours, at(22, "19:00"))).toBe(false);
});

test("Sunday night carries on into Monday morning", () => {
  const hours: Hours = { ...CLOSED, sunday: [["20:00", "01:00"]] };
  expect(isOpen(hours, at(28, "00:30"))).toBe(true);
  expect(isOpen(hours, at(21, "00:30"))).toBe(true);
  expect(isOpen(hours, at(22, "00:30"))).toBe(false);
});

test("closing at midnight", () => {
  const hours: Hours = { ...CLOSED, monday: [["17:30", "00:00"]] };
  expect(isOpen(hours, at(21, "23:59"))).toBe(true);
  expect(isOpen(hours, at(22, "00:00"))).toBe(false);
});

test("open 24 hours", () => {
  const hours: Hours = { ...CLOSED, monday: [["00:00", "24:00"]] };
  expect(isOpen(hours, at(21, "00:00"))).toBe(true);
  expect(isOpen(hours, at(21, "23:59"))).toBe(true);
  expect(isOpen(hours, at(22, "00:00"))).toBe(false);
});

test("the day is Singapore's, wherever the phone is", () => {
  expect(today(new Date("2026-12-21T15:59:00Z"))).toBe("monday");
  expect(today(new Date("2026-12-21T16:00:00Z"))).toBe("tuesday");
});

test("times are written the way people say them", () => {
  expect(formatTimes(["08:30", "20:00"])).toBe("8:30 am – 8 pm");
  expect(formatTimes(["12:00", "00:00"])).toBe("12 pm – 12 am");
  expect(formatTimes(["00:00", "24:00"])).toBe("Open 24 hours");
});
