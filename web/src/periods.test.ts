import { test, expect } from "vitest";
import { aggregate, period, type Data } from "./periods";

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
