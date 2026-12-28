import { describe, expect, it } from "vitest";
import type { Season, Spell } from "./data";
import { bestDay, openOdds } from "./odds";

const summer = (year: number, spells: Spell[], complete = true): Season => ({ year, openDays: 1, complete, spells });

describe("openOdds", () => {
  it("counts the summers that were open on each day, ends included", () => {
    const odds = openOdds([summer(2025, [["2025-06-02", "2025-06-04"]]), summer(2026, [["2026-06-04", "2026-06-05"]])]);
    expect(odds.slice(0, 6).map((o) => o.open)).toEqual([0, 1, 1, 2, 1, 0]);
    expect(odds[0]!.summers).toBe(2);
  });
  it("uses the last 20 finished summers only", () => {
    const old = Array.from({ length: 25 }, (_, i) => summer(2002 + i, i < 5 ? [["2002-06-01", "2002-06-01"]] : []));
    const running = summer(2027, [["2027-06-01", "2027-06-01"]], false);
    expect(openOdds([...old, running])[0]).toEqual({ day: 0, open: 0, summers: 20 });
  });
});

describe("bestDay", () => {
  it("takes the middle of the longest best run", () => {
    const at = (open: number, day: number) => ({ day, open, summers: 20 });
    expect(bestDay([5, 9, 1, 9, 9, 9, 2].map(at)).day).toBe(4);
  });
});
