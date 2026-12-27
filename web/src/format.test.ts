import { describe, expect, it } from "vitest";
import { decodeCells } from "./data";
import { describeSeason, payout, roughDollars, seasonDay } from "./format";

describe("decodeCells", () => {
  it("expands run lengths", () => {
    expect(decodeCells("a2e1f3", 6)).toEqual([0, 0, 4, 5, 5, 5]);
  });
  it("refuses a map of the wrong size", () => {
    expect(() => decodeCells("a2", 3)).toThrow("holds 2 cells, expected 3");
  });
});

describe("describeSeason", () => {
  it("names the first and last open day", () => {
    const season = { year: 2020, openDays: 105, complete: true, spells: [["2020-07-17", "2020-10-29"]] as [string, string][] };
    expect(describeSeason(season)).toBe("Open 105 days between July 17 and October 29.");
  });
  it("says when a year never opened", () => {
    expect(describeSeason({ year: 1985, openDays: 0, complete: true, spells: [] })).toBe("Never open that year.");
  });
  it("does not call a running season closed", () => {
    expect(describeSeason({ year: 2027, openDays: 0, complete: false, spells: [] })).toBe("Not open yet this year.");
  });
});

describe("numbers", () => {
  it("lines every year up on June 1", () => {
    expect([seasonDay("2020-06-01"), seasonDay("2021-07-01")]).toEqual([0, 30]);
  });
  it("pays only for days below the limit", () => {
    expect([payout(51, 60, 10_000), payout(70, 60, 10_000)]).toEqual([90_000, 0]);
  });
  it("rounds prices to the nearest thousand", () => {
    expect(roughDollars(103_194.7)).toBe("$103,000");
  });
});
