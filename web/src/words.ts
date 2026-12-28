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
    : `The ice forecast matched ${count} of ${links.length} freight and gas prices.`;
}

export function subline({ links, through }: SiteData["priceTest"]): string {
  const most = Math.max(...links.map((l) => l.summers));
  return `Up to ${most} summers of satellite ice maps, through ${through}, tested against ${NUMBER[links.length]!.toLowerCase()} prices.`;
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
    openingStop(site),
    { value: days(Math.round(forecast?.days ?? trend)), note: `open in ${year}, off by ${miss} on average` },
  ];
}

function openingStop({ opening, dataThrough }: SiteData): Stop {
  const usual = shortDate(opening.day);
  return dataThrough > opening.day
    ? { value: "Not open yet", note: `usually open by ${usual}` }
    : { value: usual, note: `usual opening, off by ${Math.round(opening.miss)} days on average` };
}

export function linksTitle(links: PriceLink[]): string {
  const count = links.filter((l) => l.found).length;
  const barely = count === 1 && links.some((l) => l.found && l.link - l.needed < 0.1);
  return `${NUMBER[count]} price${count > 1 ? "s" : ""} moved with the season${barely ? ", barely" : ""}`;
}

const isIndex = (link: PriceLink): boolean => link.name === "bulk_freight";

/** The bulk index is already in percent of its own trend, so it moves in points. */
function sizeWords(link: PriceLink, change: number): string {
  const size = 100 * Math.abs(isIndex(link) ? change : Math.expm1(change));
  return `${size.toFixed(0)}${isIndex(link) ? " points" : "%"}`;
}

export function linksWords(links: PriceLink[]): string[] {
  return [...links.filter((l) => l.found).map(foundWords), limitWords(links)];
}

function foundWords(link: PriceLink): string {
  const way = link.changePer10Days < 0 ? "cheaper" : "dearer";
  const size = `${PRICE_LABEL[link.name]} was about ${sizeWords(link, link.changePer10Days)} ${way} for every 10 extra open days.`;
  const called = link.forecastFound ? "Our forecast matched it" : "Our forecast could not call it";
  const isFreight = !link.name.startsWith("gas");
  return `${size} ${called}${isFreight ? ", and too few ships use the route to explain it" : ""}.`;
}

/** The test is blunt, and bluntest for the price that jumps around most. */
function limitWords(links: PriceLink[]): string {
  const prices = links.filter((l) => !isIndex(l));
  const hardest = prices.reduce((a, b) => (b.smallestEffect > a.smallestEffect ? b : a));
  const name = PRICE_LABEL[hardest.name];
  return `Only big effects would show. For ${name.charAt(0).toLowerCase()}${name.slice(1)}, that means ${sizeWords(hardest, hardest.smallestEffect)} for every 10 days.`;
}

export const effectWords = (link: PriceLink): string => `${PRICE_LABEL[link.name]}: ${sizeWords(link, link.smallestEffect)}`;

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
