import type { IssueName, Luck, PriceLink, SavedForecast, Season, SiteData, Skill } from "./data";
import { days, dollars, payout, seasonDate, shortDate } from "./format";
import type { DayOdds } from "./odds";

export const ISSUE_LABEL: Record<IssueName, string> = { june: "June 1", july: "July 1" };
export const PRICE_LABEL: Record<PriceLink["name"], string> = {
  gas_europe: "Gas in Europe",
  gas_gap: "Gas in Asia against Europe",
  bulk_freight: "Bulk freight",
  sea_freight: "US deep sea freight",
};
const NUMBER = ["No", "One", "Two", "Three", "Four"];

export interface Stop {
  value: string;
  note: string;
}

/** The newest saved forecast for the coming season, if there is one. */
export function currentForecast(site: SiteData): SavedForecast | undefined {
  return site.saved.filter((f) => f.year === site.next.year).at(-1);
}

/** This summer's season, from its first open day until November 30. */
export function runningSeason(site: SiteData): Season | undefined {
  return site.seasons.find((s) => s.year === site.next.year && !s.complete && s.openDays > 0);
}

const predicted = (links: PriceLink[]): number => links.filter((l) => l.forecastFound).length;

export function headline(links: PriceLink[]): string {
  const count = predicted(links);
  return count === 0
    ? "Arctic ice did not predict freight or gas prices."
    : `Arctic ice predicted ${count} of ${links.length} freight and gas prices.`;
}

export function subline(links: PriceLink[]): string {
  const most = Math.max(...links.map((l) => l.summers));
  return `Up to ${most} summers of satellite ice maps, tested against ${NUMBER[links.length]!.toLowerCase()} prices.`;
}

/** The chain from ice to prices, one stop for each link. */
export function stops(site: SiteData): Stop[] {
  const { ships, priceTest } = site;
  const crossings = ships.crossings[ships.latest]!;
  const share = (ships.cargoShare * 100).toFixed(2);
  return [
    ...seasonStops(site),
    { value: `${crossings} crossings`, note: `in ${ships.latest}, ${share}% of sea cargo` },
    { value: `${predicted(priceTest.links)} of ${priceTest.links.length} prices`, note: "called by our forecast" },
  ];
}

function seasonStops(site: SiteData): Stop[] {
  const { year, trend } = site.next;
  const running = runningSeason(site);
  if (running) {
    return [
      { value: shortDate(running.spells[0]![0]), note: `the route opened in ${year}` },
      { value: days(running.openDays), note: "open so far" },
    ];
  }
  const forecast = currentForecast(site);
  const skill = site.tests[forecast?.issue ?? "june"].skill;
  const miss = Math.round(forecast?.published === "ridge" ? skill.ridge_miss : skill.trend_miss);
  return [
    { value: shortDate(site.opening.day), note: `usual opening, ±${Math.round(site.opening.miss)} days` },
    { value: days(Math.round(forecast?.days ?? trend)), note: `open in ${year}, ±${miss}` },
  ];
}

export function linksTitle(links: PriceLink[]): string {
  const count = links.filter((l) => l.found).length;
  const barely = count === 1 && links.some((l) => l.found && l.link - l.needed < 0.1);
  return `${NUMBER[count]} price${count > 1 ? "s" : ""} moved with the season${barely ? ", barely" : ""}`;
}

export function linksWords(links: PriceLink[]): string[] {
  const found = links.filter((l) => l.found);
  const fewest = Math.min(...links.map((l) => l.summers));
  const small = `With ${fewest} to ${Math.max(...links.map((l) => l.summers))} summers, small effects would not show.`;
  const each = found.map((l) => {
    const size = Math.abs(l.changePer10Days * 100).toFixed(0);
    const way = l.changePer10Days < 0 ? "cheaper" : "dearer";
    const called = l.forecastFound ? "Our forecast called it." : "Our forecast could not call it, and too few ships use the route to explain it.";
    return `${PRICE_LABEL[l.name]} was about ${size}% ${way} for every 10 extra open days. ${called}`;
  });
  return [...each, small];
}

/** The bulk index is already in percent of its own trend, so it moves in points. */
export function effectWords(link: PriceLink): string {
  const isIndex = link.name === "bulk_freight";
  const size = 100 * (isIndex ? link.smallestEffect : Math.expm1(link.smallestEffect));
  return `${PRICE_LABEL[link.name]}: ${size.toFixed(0)}${isIndex ? " points" : "%"}`;
}

export const bestDayWords = (best: DayOdds): string =>
  `Best odds: ${seasonDate(best.day)}, open in ${best.open} of the last ${best.summers} summers.`;

export function priceWords(site: SiteData): string[] {
  const { strikeDays, dollarsPerDay } = site.contract;
  const last = site.seasons.filter((s) => s.complete).at(-1)!;
  const paid = payout(last.openDays, strikeDays, dollarsPerDay);
  return [
    `A contract that pays ${dollars(dollarsPerDay)} for each open day short of ${strikeDays}. In ${last.year} it would have paid ${paid ? dollars(paid) : "nothing"}.`,
  ];
}

/** The luck check covers one set of test years, so it is left out once the years move on. */
export function recordWords(issue: IssueName, skill: Skill, luck: Luck | undefined): string[] {
  const numbers = `${ISSUE_LABEL[issue]} forecasts missed by ${skill.ridge_miss.toFixed(1)} days on average, a plain trend line by ${skill.trend_miss.toFixed(1)}.`;
  if (!skill.ridgeIsBetter) return [numbers, "Too close to call, so we publish the trend line."];
  if (!luck) return [numbers];
  const allRecent = luck.gainBeforeRecent < 0.5;
  return [numbers, allRecent ? `All of that gain is since ${luck.recentFrom}, so it may be luck.` : "The gain may still be luck."];
}

export function savingWords(site: SiteData): string {
  const start = site.saved.length ? "" : `, starting in ${site.next.year}`;
  return `Forecasts are saved each June 1 and July 1${start}. They are scored in November and never edited.`;
}
