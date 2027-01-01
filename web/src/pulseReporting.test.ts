import { expect, it } from "vitest";
import { nextPriceCheck, overdue, lastRefresh, liveSummary } from "./pulseReporting";
it("rolls UTC checks over midnight", () => {
  expect(nextPriceCheck(Date.parse("2026-12-31T21:17Z"))).toBe("2027-01-01T03:17:00.000Z");
  expect(nextPriceCheck(Date.parse("2026-12-31T03:17Z"))).toBe("2026-12-31T06:17:00.000Z");
  expect(nextPriceCheck(Date.parse("2026-12-31T06:17Z"))).toBe("2026-12-31T08:17:00.000Z");
  expect(nextPriceCheck(Date.parse("2026-12-31T09:17Z"))).toBe("2026-12-31T10:17:00.000Z");
  expect(nextPriceCheck(Date.parse("2026-12-31T09:16Z"))).toBe("2026-12-31T09:17:00.000Z");
});
it("keeps the last good timestamp on failure", () => {
  const log = { failed: true, checked: "2026-12-29T15:17Z", lastSuccess: "2026-12-29T03:16Z" };
  expect(lastRefresh(log)).toBe(log.lastSuccess);
  expect(overdue(log, Date.parse(log.checked))).toBe(true);
  expect(lastRefresh({ ...log, lastSuccess: undefined })).toBeUndefined();
});
it("only compares settled pairs", () => {
  const entry = {
    signal: false,
    progress: 7,
    result: { actual: false, end: "2026-12-22", checked: "2026-12-23" },
  };
  const matched = {
    "2026-12-01": entry,
    "2026-12-02": { ...entry, suspended: true },
    "2026-12-03": { ...entry, progress: 6 },
    "2026-12-04": entry,
  };
  const selector = { "2026-12-01": { signal: true }, "2026-12-03": entry };
  expect(liveSummary({ matched, selector, adaptive: matched, reverse: matched })).toEqual({
    count: 1,
    waiting: 1,
    unpaired: 1,
    suspended: 1,
    latest: "2026-12-23",
    correct: { original: 1, reverse: 1, adaptive: 1, selector: 0 },
  });
});
