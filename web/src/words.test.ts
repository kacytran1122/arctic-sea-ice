import { describe, expect, it } from "vitest";
import type { Luck, SiteData, Skill } from "./data";
import { headline, priceWords, recordWords, subline } from "./words";

const skill: Skill = {
  trend_miss: 23.05, ridge_miss: 21.78, gain: 1.26, gain_low: 0.4, gain_high: 2.2,
  years_ridge_closer: 12, years: 20, ridgeIsBetter: true,
};
const luck: Luck = { gainBeforeRecent: 0, gainRecent: 4.2, recentFrom: 2021, shuffledAsGoodPercent: 5.4 };
const price = { expected: 1, low: 0, high: 2, chance_of_payout: 0.5 };
const site: SiteData = {
  dataThrough: "2026-12-26",
  contract: { strikeDays: 60, dollarsPerDay: 10_000 },
  seasons: [],
  next: { year: 2027, trend: 62 },
  prices: { burn: price, warming: price },
  tests: { june: { skill, years: [] }, july: { skill, years: [] } },
  luck: { june: luck, july: luck },
  saved: [],
};
const saved = {
  year: 2027, issue: "june" as const, due: "2027-06-01", saved_on: "2027-06-01", trend: 62, days: 48.4,
  published: "ridge" as const, price, score: null,
};

describe("headline", () => {
  it("uses the trend line until a forecast is saved", () => {
    expect(headline(site)).toContain("In 2027");
    expect(headline(site)).toContain("about 62 days");
    expect(subline(site)).toContain("off by 23 days");
  });
  it("switches to the saved forecast", () => {
    const later = { ...site, saved: [saved] };
    expect(headline(later)).toContain("about 48 days");
    expect(subline(later)).toMatch(/^Forecast saved for June 1\. .*off by 22 days/);
  });
  it("counts the days so far once the route has opened", () => {
    const seasons = [{ year: 2027, openDays: 12, complete: false, spells: [["2027-08-10", "2027-08-21"]] as [string, string][] }];
    const summer = { ...site, seasons, saved: [saved] };
    expect(headline(summer)).toBe("In 2027, the sea route north of Russia has been open for 12 days so far.");
    expect(subline(summer)).toContain("The forecast saved for June 1 was 48 days");
    expect(subline({ ...summer, saved: [] })).toContain("The trend line pointed to 62 days");
  });
  it("keeps the forecast up while the route is still shut", () => {
    const seasons = [{ year: 2027, openDays: 0, complete: false, spells: [] }];
    expect(headline({ ...site, seasons, saved: [saved] })).toContain("should be open for about 48 days");
  });
  it("ignores forecasts for seasons that are over", () => {
    expect(headline({ ...site, next: { year: 2028, trend: 64 }, saved: [saved] })).toContain("about 64 days");
  });
});

describe("priceWords", () => {
  const seasons = [{ year: 2026, openDays: 51, complete: true, spells: [] }];
  const at = (burn: number, warming: number): string =>
    priceWords({ ...site, seasons, prices: { burn: { ...price, expected: burn }, warming: { ...price, expected: warming } } }).join(" ");
  it("says the price is lower only when it is", () => {
    expect(at(181_000, 103_000)).toContain("the fair price is lower");
    expect(at(181_000, 193_000)).toContain("does not make it cheaper");
  });
});

describe("recordWords", () => {
  it("does not oversell a small gain", () => {
    const text = recordWords("june", skill, luck).join(" ");
    expect(text).toContain("Only just.");
    expect(text).toContain("5 times in 100");
  });
  it("leaves out the luck check when it is for other years", () => {
    expect(recordWords("june", skill, undefined)).toHaveLength(1);
  });
  it("says so when the ice adds nothing", () => {
    const text = recordWords("june", { ...skill, ridgeIsBetter: false }, luck).join(" ");
    expect(text).toContain("Not that we can measure.");
    expect(text).toContain("published forecast is the trend line");
  });
});
