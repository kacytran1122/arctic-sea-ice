import { utc } from "./format";
export type Mode = "Daily" | "Weekly" | "Monthly";
export interface Ice {
  day: string;
  open: boolean | null;
  final: boolean;
  seas: (number | null)[];
}
export interface Forecast {
  lead: number;
  target: string;
  p: number;
  n: number;
  matched: boolean;
  score?: { actual: boolean; error: number; baseline: number };
}
export interface Issue {
  issued: string;
  input: string;
  forecasts: Forecast[];
}
export interface Data {
  ice: Ice[];
  issues: Issue[];
  ports: string[];
  feeds: Record<string, Record<string, number>> & { calls?: Record<string, number[]> };
}
export const mean = (xs: number[]) => xs.reduce((s, x) => s + x, 0) / xs.length;
export function period(day: string, mode: Mode) {
  if (mode === "Daily") return day;
  if (mode === "Monthly") return day.slice(0, 7) + "-01";
  const d = utc(day);
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
}
export function aggregate(data: Data, mode: Mode) {
  const groups = new Map<string, Ice[]>();
  for (const r of data.ice) {
    const k = period(r.day, mode);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k)!.push(r);
  }
  const forecasts = data.issues.flatMap((i) => i.forecasts).filter((f) => f.score);
  return Array.from(groups, ([day, rows]) => {
    const valid = rows.filter((r) => r.open !== null);
    const calls = rows.flatMap((r) => {
      const c = data.feeds.calls?.[r.day];
      return c ? [c] : [];
    });
    const ports = data.ports.map((_, i) => calls.reduce((s, c) => s + c[i]!, 0));
    const seas = [0, 1, 2, 3].map((i) => (valid.length ? mean(valid.map((r) => r.seas[i]!)) : null));
    const scored = forecasts.filter((f) => period(f.target, mode) === day);
    const d = utc(day);
    const total =
      mode === "Daily"
        ? 1
        : mode === "Weekly"
          ? 7
          : new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
    return {
      day,
      total,
      seas,
      ports,
      scored,
      iceDays: valid.length,
      open: valid.filter((r) => r.open).length,
      portDays: calls.length,
      count: calls.length ? ports.reduce((s, c) => s + c, 0) : null,
    };
  });
}
