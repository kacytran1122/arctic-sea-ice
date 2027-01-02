/** Scoring helpers for the daily futures study. Pure functions, no page access. */
export const HORIZONS = ["1", "3", "7", "14"] as const;
/** One track for every period, so picking a year never rescales the chart. */
export const SCALE = { low: 45, high: 75, coin: 50, ticks: [50, 55, 60, 65, 70] } as const;
/** 5% shared across the four horizons, fixed before scoring. */
export const CUTOFF = 0.05 / HORIZONS.length;

export type Count = { n: number; base: number; ice: number };
export type Result = Count & { p: number; years: Record<string, Count> };

export const share = (hits: number, n: number): number => (100 * hits) / n;
export const gain = (c: Count): number => share(c.ice, c.n) - share(c.base, c.n);
export const passes = (r: Result): boolean => r.ice > r.base && r.p < CUTOFF;

/** Where a percentage sits along the track, from 0 at the left to 100 at the right. */
export function position(percent: number): number {
  const place = (100 * (percent - SCALE.low)) / (SCALE.high - SCALE.low);
  return Math.min(100, Math.max(0, place));
}

/** A number with its sign, or no sign when it rounds to zero. */
export function signed(value: number, digits = 0): string {
  const size = Math.abs(value).toFixed(digits);
  if (Number(size) === 0) return size;
  return (value < 0 ? "−" : "+") + size;
}

/** Extra correct calls each year from adding ice. The luck test shuffles the signs of these. */
export const yearlyExtra = (r: Result): { year: string; extra: number }[] =>
  Object.entries(r.years).map(([year, c]) => ({ year, extra: c.ice - c.base }));

export function verdict(results: readonly Result[]): { title: string; note: string } {
  const gains = results.map(gain);
  const range = `${signed(Math.min(...gains), 1)} to ${signed(Math.max(...gains), 1)} points`;
  const passed = results.filter(passes).length;
  const moved = `Adding route ice moved accuracy by ${range}.`;
  if (passed === 0)
    return { title: "No clear edge at any horizon.", note: `${moved} No horizon passed our test for luck.` };
  return {
    title: `A clear edge at ${passed} of ${results.length} horizons.`,
    note: `${moved} ${passed} passed our test for luck.`,
  };
}
