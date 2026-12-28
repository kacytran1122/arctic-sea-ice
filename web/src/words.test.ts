import { describe, expect, it } from "vitest";
import type { Luck, PriceLink, SiteData, Skill } from "./data";
import { effectWords, headline, linksTitle, linksWords, priceWords, recordWords, savingWords, stops, subline } from "./words";

const skill: Skill = {
  trend_miss: 23.05, ridge_miss: 21.78, gain: 1.26, gain_low: 0.4, gain_high: 2.2,
  years_ridge_closer: 12, years: 20, ridgeIsBetter: true,
};
const luck: Luck = { gainBeforeRecent: 0, gainRecent: 4.2, recentFrom: 2021, shuffledAsGoodPercent: 5.4 };
const price = { expected: 1, low: 0, high: 2, chance_of_payout: 0.5 };
const weak = { link: 0.2, luck_corrected: 0.8 };
const noLink: PriceLink = {
  name: "gas_europe", first_year: 2018, summers: 9, link: -0.28, luck_corrected: 1, needed: 0.75, found: false,
  forecast: { june: weak, july: weak }, forecastFound: false, smallestEffect: 0.22, changePer10Days: 0.01,
};
const freight: PriceLink = {
  ...noLink, name: "sea_freight", summers: 17, link: 0.56, luck_corrected: 0.043, needed: 0.54, found: true, changePer10Days: -0.0094,
};
const site: SiteData = {
  dataThrough: "2026-12-26",
  contract: { strikeDays: 60, dollarsPerDay: 10_000 },
  seasons: [],
  next: { year: 2027, trend: 62 },
  opening: { day: "2027-08-19", miss: 11.3 },
  ships: { crossings: { 2025: 103, 2026: 175 }, latest: 2026, cargoShare: 0.00051 },
  priceTest: { through: 2026, links: [noLink, freight] },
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
  it("says no when the forecast called nothing, even if a price moved with the real season", () => {
    expect(headline([noLink, freight])).toBe("Arctic ice did not predict freight or gas prices.");
  });
  it("counts the prices the forecast did call", () => {
    expect(headline([noLink, { ...freight, forecastFound: true }])).toContain("matched 1 of 2");
  });
  it("gives the longest record tested", () => {
    expect(subline(site.priceTest)).toBe("Up to 17 summers of satellite ice maps, through 2026, tested against two prices.");
  });
});

describe("stops", () => {
  it("runs from the usual opening to the prices", () => {
    expect(stops(site).map((s) => s.value)).toEqual(["Aug 19", "62 days", "175 crossings", "0 of 2 prices"]);
    expect(stops(site)[2]!.note).toBe("in 2026, 0.05% of sea cargo");
  });
  it("switches to the saved forecast and its own usual miss", () => {
    const [, length] = stops({ ...site, saved: [saved] });
    expect(length).toEqual({ value: "48 days", note: "open in 2027, off by 22 on average" });
  });
  it("shows the real season once the route has opened", () => {
    const seasons = [{ year: 2027, openDays: 12, complete: false, spells: [["2027-08-10", "2027-08-21"]] as [string, string][] }];
    const [opened, length] = stops({ ...site, seasons, saved: [saved] });
    expect(opened).toEqual({ value: "Aug 10", note: "the route opened in 2027" });
    expect(length).toEqual({ value: "12 days", note: "open so far" });
  });
  it("does not promise an opening date that has passed", () => {
    expect(stops(site)[0]!.note).toBe("usual opening, off by 11 days on average");
    expect(stops({ ...site, dataThrough: "2027-08-25" })[0]).toEqual({ value: "Not open yet", note: "usually open by Aug 19" });
  });
  it("keeps the forecast up while the route is still shut", () => {
    const seasons = [{ year: 2027, openDays: 0, complete: false, spells: [] }];
    expect(stops({ ...site, seasons, saved: [saved] })[1]!.value).toBe("48 days");
  });
  it("ignores forecasts for seasons that are over", () => {
    expect(stops({ ...site, next: { year: 2028, trend: 64 }, saved: [saved] })[1]!.value).toBe("64 days");
  });
});

describe("price links", () => {
  it("does not oversell a link that only just passes", () => {
    expect(linksTitle([noLink, freight])).toBe("One price moved with the season, barely");
    expect(linksTitle([noLink])).toBe("No price moved with the season");
  });
  it("gives the size, the direction and the catch", () => {
    const text = linksWords([noLink, freight]).join(" ");
    expect(text).toContain("US deep sea freight was about 1% cheaper for every 10 extra open days.");
    expect(text).toContain("Our forecast could not call it");
    expect(text).toContain("Only big effects would show. For gas in Europe, that means 25% for every 10 days.");
  });
  it("uses points for the bulk index and blames ships only for freight", () => {
    const bulk = linksWords([{ ...freight, name: "bulk_freight", changePer10Days: -0.03 }, noLink])[0];
    expect(bulk).toContain("about 3 points cheaper");
    const gas = linksWords([{ ...noLink, found: true }])[0];
    expect(gas).not.toContain("ships");
  });
});

describe("effectWords", () => {
  it("gives a percent for prices and points for the bulk index", () => {
    expect(effectWords(noLink)).toBe("Gas in Europe: 25%");
    expect(effectWords({ ...noLink, name: "bulk_freight", smallestEffect: 0.14 })).toBe("Bulk freight: 14 points");
  });
});

describe("priceWords", () => {
  const paidIn = (openDays: number): string =>
    priceWords({ ...site, seasons: [{ year: 2026, openDays, complete: true, spells: [] }] }).join(" ");
  it("says what the last season would have paid", () => {
    expect(paidIn(51)).toContain("In 2026 it would have paid $90,000.");
    expect(paidIn(73)).toContain("would have paid nothing.");
  });
});

describe("recordWords", () => {
  it("does not oversell a small gain", () => {
    expect(recordWords("june", skill, luck).join(" ")).toContain("since 2021, so it may be luck");
  });
  it("leaves out the luck check when it is for other years", () => {
    expect(recordWords("june", skill, undefined)).toHaveLength(1);
  });
  it("says so when the ice adds nothing", () => {
    expect(recordWords("june", { ...skill, ridgeIsBetter: false }, luck).join(" ")).toContain("we publish the trend line");
  });
});

it("says when forecasts start only until the first one is saved", () => {
  expect(savingWords(site)).toContain("July 1, starting in 2027.");
  expect(savingWords({ ...site, saved: [saved] })).toContain("July 1. They are");
});
