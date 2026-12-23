import { expect, test } from "vitest";
import { groupPins } from "./groupPins";

const pin = (id: string, x: number, y = 0) => ({ id, x, y });
const ids = (groups: { id: string }[][]) => groups.map((group) => group.map((one) => one.id));

test("pins too close to tap separately share a group", () => {
  expect(ids(groupPins([pin("a", 0), pin("b", 100), pin("c", 10)], 44))).toEqual([["a", "c"], ["b"]]);
});

test("pins exactly far enough apart stay separate", () => {
  expect(ids(groupPins([pin("a", 0), pin("b", 44)], 44))).toEqual([["a"], ["b"]]);
});

test("the open place always keeps its own pin", () => {
  expect(ids(groupPins([pin("a", 0), pin("b", 1), pin("c", 2)], 44, "b"))).toEqual([["b"], ["a", "c"]]);
});
