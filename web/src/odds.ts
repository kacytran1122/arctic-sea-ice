import type { Season } from "./data";
import { seasonDay } from "./format";

const SEASON_DAYS = 183; // June 1 to November 30
const SUMMERS = 20;

export interface DayOdds {
  day: number; // days after June 1
  open: number; // summers the route was open on that day
  summers: number;
}

/** For each day of the season, how many of the last 20 summers had an open route. */
export function openOdds(seasons: Season[]): DayOdds[] {
  const recent = seasons.filter((s) => s.complete).slice(-SUMMERS);
  const spells = recent.flatMap((s) => s.spells.map(([from, to]) => [seasonDay(from), seasonDay(to)] as const));
  return Array.from({ length: SEASON_DAYS }, (_, day) => ({
    day,
    open: spells.filter(([from, to]) => from <= day && day <= to).length,
    summers: recent.length,
  }));
}

/** The middle of the longest run of days that share the best odds. */
export function bestDay(odds: DayOdds[]): DayOdds {
  const most = Math.max(...odds.map((o) => o.open));
  const runs = odds.reduce<DayOdds[][]>((all, o) => {
    if (o.open !== most) return all;
    const last = all.at(-1);
    const follows = last?.at(-1)?.day === o.day - 1;
    return follows ? [...all.slice(0, -1), [...last!, o]] : [...all, [o]];
  }, []);
  const longest = runs.reduce((best, run) => (run.length > best.length ? run : best));
  return longest[Math.floor((longest.length - 1) / 2)]!;
}
