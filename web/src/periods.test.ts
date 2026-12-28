import { test, expect } from "vitest";
import { aggregate, period, pairedScores, type Data } from "./periods";

test("Monday starts cross UTC year boundaries", () => {
  expect(period("2027-01-03", "Weekly")).toBe("2026-12-28");
  expect(period("2027-01-04", "Weekly")).toBe("2027-01-04");
});
test("keep unreported calls apart from observed zeros and flag partial periods", () => {
  const data: Data = {
    ports: ["A"],
    issues: [],
    feeds: {},
    ice: [true, false, null].map((open, i) => ({
      day: "2028-02-0" + (i + 1),
      open,
      final: true,
      seas: [10 + i, 20, 30, 40],
    })),
  };
  Object.assign(data.feeds, { calls: { "2028-02-01": [0], "2028-02-02": [3] } });
  expect(aggregate(data, "Daily").map((r) => r.count)).toEqual([0, 3, null]);
  expect(aggregate(data, "Monthly")[0]).toMatchObject({
    open: 1,
    iceDays: 2,
    portDays: 2,
    total: 29,
    count: 3,
    seas: [10.5, 20, 30, 40],
  });
});

test("compare the same settled targets, including zero probabilities and ignoring unpaired issues", () => {
  const f = {
    target: "2027-01-01",
    lead: 1,
    matched: true,
    n: 100,
    p: 0.2,
    trend: 0.5,
    score: { actual: true, error: 0.64, baseline: 1 },
  };
  const rows = [
    f,
    { ...f, lead: 3, p: 0.6, trend: 0 },
    { ...f, target: "2026-12-31", p: 0.7, score: { ...f.score, actual: false } },
    { ...f, trend: undefined },
    { ...f, target: "2027-01-02", score: undefined },
  ];
  const daily = pairedScores(rows, "Daily");
  expect(daily.rows).toHaveLength(3);
  expect(daily.rows[0]).toMatchObject({
    day: "2027-01-01",
    n: 2,
    open: 2,
    trend: { accuracy: 0.5, recall: 0.5, brier: 0.625 },
  });
  expect(daily.total).toMatchObject({
    n: 3,
    pending: 1,
    original: { falseAlarms: 1, correct: 1 },
    trend: { falseAlarms: 1, hits: 1 },
  });
  const weekly = pairedScores(rows, "Weekly");
  expect(weekly.rows).toHaveLength(1);
  expect(weekly.rows[0]).toMatchObject({ day: "2026-12-28", n: 3, pending: 1 });
  const monthly = pairedScores(rows, "Monthly", 1);
  expect(monthly.rows).toHaveLength(2);
  expect(monthly.rows[0]).toMatchObject({
    n: 1,
    pending: 1,
    trend: { accuracy: 1 },
    original: { accuracy: 0 },
  });
  expect(monthly.rows[1]!.trend.recall).toBeNull();
  expect(daily.rows[2]!.trend.accuracy).toBeNull();
});
