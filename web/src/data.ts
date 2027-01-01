/** The shapes written by src/seaice/publish.py and map_store.py. */

export type Spell = [string, string];
export type IssueName = "june" | "july";

export interface Season {
  year: number;
  openDays: number;
  complete: boolean;
  spells: Spell[];
}

export interface Price {
  expected: number;
  low: number;
  high: number;
  chance_of_payout: number;
}

export interface PastYear {
  year: number;
  actual: number;
  trend: number;
  ridge: number;
}

export interface Skill {
  trend_miss: number;
  ridge_miss: number;
  gain: number;
  gain_low: number;
  gain_high: number;
  years_ridge_closer: number;
  years: number;
  ridgeIsBetter: boolean;
}

export interface Luck {
  gainBeforeRecent: number;
  gainRecent: number;
  recentFrom: number;
  shuffledAsGoodPercent: number;
}

export interface Score {
  openDays: number;
  miss: number;
  trendMiss: number;
  payout: number;
  final: boolean;
}

export interface SavedForecast {
  year: number;
  issue: IssueName;
  due: string;
  saved_on: string;
  trend: number;
  days: number;
  published: "ridge" | "trend";
  price: Price;
  score: Score | null;
}

export interface ForecastLink {
  link: number;
  luck_corrected: number;
}

/** How one price moved with the season. Written by scripts/price_test.py. */
export interface PriceLink {
  name: "gas_europe" | "gas_gap" | "bulk_freight" | "sea_freight";
  first_year: number;
  summers: number;
  link: number;
  luck_corrected: number;
  needed: number;
  found: boolean;
  forecast: Record<IssueName, ForecastLink>;
  forecastFound: boolean;
  smallestEffect: number;
  changePer10Days: number;
}

export interface Ships {
  crossings: Record<string, number>;
  latest: number;
  cargoShare: number;
}

export interface SiteData {
  dataThrough: string;
  contract: { strikeDays: number; dollarsPerDay: number };
  seasons: Season[];
  next: { year: number; trend: number };
  opening: { day: string; miss: number };
  ships: Ships;
  priceTest: { through: number; links: PriceLink[] };
  prices: { burn: Price; warming: Price };
  tests: Record<IssueName, { skill: Skill; years: PastYear[] }>;
  luck: Partial<Record<IssueName, Luck>>;
  saved: SavedForecast[];
}

export interface IceMap {
  day: string;
  cells: string;
  path: [number, number][] | null;
}

export interface MapData {
  rows: number;
  columns: number;
  years: Record<string, IceMap>;
  latest: IceMap | null;
}

/** Ice classes: 0 is open water, 4 is nearly solid ice, 5 is land or no data. */
export function decodeCells(cells: string, expected: number): number[] {
  const values = [...cells.matchAll(/([a-f])(\d+)/g)].flatMap(([, letter, count]) =>
    new Array<number>(Number(count)).fill(letter!.charCodeAt(0) - 97),
  );
  if (values.length !== expected) {
    throw new Error(`ice map holds ${values.length} cells, expected ${expected}`);
  }
  return values;
}

type Snapshot = { site: SiteData; maps: MapData; observatory: import("./periods").Data };

export async function loadAll(): Promise<Snapshot> {
  const reply = await fetch(`${import.meta.env.BASE_URL}data/arctic.json`, { cache: "no-store" });
  if (!reply.ok) throw new Error(`arctic.json: ${reply.status}`);
  const bundle = (await reply.json()) as Snapshot;
  const day = bundle.site.dataThrough;
  if (!day || bundle.maps.latest?.day !== day || bundle.observatory.ice.at(-1)?.day !== day)
    throw new Error("Arctic snapshot dates disagree");
  return bundle;
}
