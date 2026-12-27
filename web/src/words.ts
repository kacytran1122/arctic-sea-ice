import type { IssueName, Luck, SavedForecast, Season, SiteData, Skill } from "./data";
import { days, dollars, payout } from "./format";

export const ISSUE_LABEL: Record<IssueName, string> = { june: "June 1", july: "July 1" };
const CLEAR_GAIN_DAYS = 5; // docs/method.md: a smaller gain cannot be told from luck

/** The newest saved forecast for the coming season, if there is one. */
export function currentForecast(site: SiteData): SavedForecast | undefined {
  return site.saved.filter((f) => f.year === site.next.year).at(-1);
}

/** This summer's season, from its first open day until November 30. */
export function runningSeason(site: SiteData): Season | undefined {
  return site.seasons.find((s) => s.year === site.next.year && !s.complete && s.openDays > 0);
}

export function headline(site: SiteData): string {
  const running = runningSeason(site);
  if (running) {
    return `In ${running.year}, the sea route north of Russia has been open for ${days(running.openDays)} so far.`;
  }
  const expected = Math.round(currentForecast(site)?.days ?? site.next.trend);
  return `In ${site.next.year}, the sea route north of Russia should be open for about ${days(expected)}.`;
}

export function subline(site: SiteData): string {
  const forecast = currentForecast(site);
  const usesIce = forecast?.published === "ridge";
  const skill = site.tests[forecast?.issue ?? "june"].skill;
  const miss = Math.round(usesIce ? skill.ridge_miss : skill.trend_miss);
  const usual = `Estimates like this have been off by ${days(miss)} on average, so treat it as a rough guide.`;
  if (runningSeason(site)) {
    const expected = days(Math.round(forecast?.days ?? site.next.trend));
    const source = forecast ? `The forecast saved for ${ISSUE_LABEL[forecast.issue]} was` : "The trend line pointed to";
    return `${source} ${expected} for the whole season. The final count comes in early December.`;
  }
  if (forecast) return `Forecast saved for ${ISSUE_LABEL[forecast.issue]}. ${usual}`;
  return `That is where the trend of the last 20 summers points. Forecasts that read the ice come on June 1 and July 1. ${usual}`;
}

export function priceWords(site: SiteData): string[] {
  const { strikeDays, dollarsPerDay } = site.contract;
  const last = site.seasons.filter((s) => s.complete).at(-1)!;
  const paid = payout(last.openDays, strikeDays, dollarsPerDay);
  return [
    `The contract pays ${dollars(dollarsPerDay)} for each day the season falls short of ${strikeDays}. The ${last.year} season lasted ${days(last.openDays)}, so it would have paid ${paid ? dollars(paid) : "nothing"}.`,
    site.prices.warming.expected < site.prices.burn.expected
      ? "Look only at the last 20 years and it seems expensive. But the trend is toward longer seasons, so a short one is less likely now, and the fair price is lower."
      : "Counting the trend does not make it cheaper this time, because recent short seasons have pulled the trend line down.",
    "The pale bars show where each price could land by luck alone. Twenty years is a short record, so they are wide.",
  ];
}

/** The luck check covers one set of test years, so it is left out once the years move on. */
export function recordWords(issue: IssueName, skill: Skill, luck: Luck | undefined): string[] {
  const numbers = `Forecasts made on ${ISSUE_LABEL[issue]} missed by ${skill.ridge_miss.toFixed(1)} days on average. The plain trend line missed by ${skill.trend_miss.toFixed(1)}.`;
  if (!skill.ridgeIsBetter) {
    return [`Not that we can measure. ${numbers}`, "So the published forecast is the trend line."];
  }
  const verdict = skill.gain < CLEAR_GAIN_DAYS ? "Only just." : "Yes.";
  if (!luck) return [`${verdict} ${numbers}`];
  const recent =
    luck.gainBeforeRecent < 0.5
      ? `All of the gain comes from ${luck.recentFrom} on. Before that, reading the ice did not help.`
      : `The gain was ${luck.gainRecent.toFixed(1)} days from ${luck.recentFrom} on, and ${luck.gainBeforeRecent.toFixed(1)} before.`;
  return [
    `${verdict} ${numbers}`,
    `${recent} Shuffling the ice data between years did as well ${Math.round(luck.shuffledAsGoodPercent)} times in 100, so luck is not ruled out.`,
  ];
}
