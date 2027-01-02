import { expect, test } from "vitest";
import { dailyAnswer, inSeason, type Call } from "./spreadCalls";

const call = (extra: Partial<Call> = {}): Call => ({
  base: "2026-12-24",
  target: "2027-01-04",
  higher: true,
  p: 0,
  normal: 0.1,
  ...extra,
});
const right = { end: "2027-08-20", correct: true, up: true, down: false };
const wrong = { end: "2027-08-20", correct: false, up: false, down: true };

test("counts July to November as the season", () => {
  expect(["2027-06-30", "2027-07-01", "2027-11-30", "2027-12-01"].map(inSeason)).toEqual([
    false,
    true,
    true,
    false,
  ]);
});

test("says there is no result before any call is scored", () => {
  const { verdict, note } = dailyAnswer({ "2026-12-28": call(), "2026-12-29": call() });
  expect(verdict).toBe("No result yet.");
  expect(note).toBe("2 calls saved, none scored. The main test covers July to November.");
});

test("uses the singular for one saved call", () => {
  expect(dailyAnswer({ "2026-12-28": call() }).note).toContain("1 call saved");
});

test("reports off-season scores without treating them as the result", () => {
  const { verdict, note } = dailyAnswer({ "2027-01-02": call(right), "2027-01-03": call(wrong) });
  expect(verdict).toBe("No summer result yet.");
  expect(note).toBe("Off season, 1 of 2 calls were right. The main test covers July to November.");
});

test("compares in-season calls with always guessing one way", () => {
  const { verdict, note } = dailyAnswer({
    "2027-08-01": call(right),
    "2027-08-02": call(wrong),
    "2027-08-03": call(right),
    "2027-12-03": call(wrong),
  });
  expect(verdict).toBe("2 of 3 calls were right.");
  expect(note).toBe("July to November. Always guessing up: 2. Always guessing down: 1.");
});

test("handles an empty ledger", () => {
  expect(dailyAnswer({}).note).toBe("No calls saved yet. The main test covers July to November.");
});
