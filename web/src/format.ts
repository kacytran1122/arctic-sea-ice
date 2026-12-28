import type { Season } from "./data";

const LONG = new Intl.DateTimeFormat("en-US", { month: "long", day: "numeric", timeZone: "UTC" });
const SHORT = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const FULL = new Intl.DateTimeFormat("en-US", { dateStyle: "long", timeZone: "UTC" });
const DOLLARS = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

export const utc = (iso: string): Date => new Date(`${iso}T00:00:00Z`);
export const dayAndMonth = (iso: string): string => LONG.format(utc(iso));
export const shortDate = (iso: string): string => SHORT.format(utc(iso));
export const fullDate = (iso: string): string => FULL.format(utc(iso));
export const dollars = (value: number): string => DOLLARS.format(value);
/** Prices are uncertain by tens of thousands, so extra digits would be false precision. */
export const roughDollars = (value: number): string => DOLLARS.format(Math.round(value / 1000) * 1000);
export const days = (count: number): string => `${count} ${count === 1 ? "day" : "days"}`;

/** Days since June 1, so that every year lines up on one calendar. */
export function seasonDay(iso: string): number {
  const date = utc(iso);
  return Math.round((date.getTime() - Date.UTC(date.getUTCFullYear(), 5, 1)) / 86_400_000);
}

/** The reverse of seasonDay, for days that belong to no single year. */
export const seasonDate = (day: number): string => LONG.format(new Date(Date.UTC(2001, 5, 1 + day)));

export function describeSeason(season: Season): string {
  const first = season.spells[0]?.[0];
  const last = season.spells.at(-1)?.[1];
  if (!first || !last) {
    return season.complete ? "Never open that year." : "Not open yet this year.";
  }
  const total = days(season.openDays);
  if (!season.complete) return `Open ${total} so far, since ${dayAndMonth(first)}.`;
  if (first === last) return `Open 1 day, ${dayAndMonth(first)}.`;
  return `Open ${total} between ${dayAndMonth(first)} and ${dayAndMonth(last)}.`;
}

export function payout(openDays: number, strikeDays: number, dollarsPerDay: number): number {
  return Math.max(strikeDays - openDays, 0) * dollarsPerDay;
}
