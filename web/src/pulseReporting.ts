/** UTC schedule in .github/workflows/gaspulse.yml. A scheduled check may run late. */
export function nextPriceCheck(now: number) {
  const date = new Date(now);
  for (const hour of [3, 6, 8, 9, 10, 15, 21]) {
    date.setUTCHours(hour, 17, 0, 0);
    if (date.getTime() > now) return date.toISOString();
  }
  date.setUTCHours(27, 17, 0, 0);
  return date.toISOString();
}
export function lastRefresh(log: { checked: string; lastSuccess?: string; failed: boolean }) {
  return log.lastSuccess ?? (log.failed ? undefined : log.checked);
}
export function overdue(log: Parameters<typeof lastRefresh>[0], now: number) {
  const stamp = lastRefresh(log);
  return !stamp || !Number.isFinite(Date.parse(stamp)) || now - Date.parse(stamp) > 12 * 3600000;
}
type Call = { signal: boolean };
type Entry = Call & {
  progress: number;
  suspended?: boolean;
  result?: { actual: boolean; end: string; checked: string };
};
type Ledger = {
  matched?: Record<string, Entry>;
  reverse?: Record<string, Call>;
  adaptive?: Record<string, Call>;
  selector?: Record<string, Call>;
};
export function validResult(day: string, row: Entry) {
  const r = row.result;
  return (
    !!r &&
    row.progress === 7 &&
    r.end > day &&
    Date.parse(r.checked) >= Date.parse(r.end) &&
    typeof r.actual === "boolean"
  );
}
export function liveSummary(log: Ledger) {
  const correct = { original: 0, reverse: 0, adaptive: 0, selector: 0 };
  let count = 0,
    latest = "",
    waiting = 0,
    suspended = 0,
    unpaired = 0;
  for (const [day, row] of Object.entries(log.matched ?? {})) {
    if (row.suspended) {
      suspended++;
      continue;
    }
    const signals = {
      original: row.signal,
      reverse: log.reverse?.[day]?.signal,
      adaptive: log.adaptive?.[day]?.signal,
      selector: log.selector?.[day]?.signal,
    };
    if (Object.values(signals).some((v) => typeof v !== "boolean")) {
      unpaired++;
      continue;
    }
    if (!row.result || !validResult(day, row)) {
      waiting++;
      continue;
    }
    count++;
    if (row.result.checked > latest) latest = row.result.checked;
    for (const key of Object.keys(correct) as (keyof typeof correct)[])
      correct[key] += Number(signals[key] === row.result.actual);
  }
  return { count, latest, waiting, suspended, unpaired, correct };
}
