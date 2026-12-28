import { expect, test } from "vitest";
import { pool } from "./replay";

test("pool dates, including years without openings", () => {
  const quiet = { days: 3, n: 3, opens: 0, hits: 0, falseOpens: 0, repeatErrors: 0, squaredError: 0 };
  expect(pool([quiet]).recall).toBeNull();
  const mixed = { days: 5, n: 5, opens: 2, hits: 1, falseOpens: 1, repeatErrors: 1, squaredError: 2 };
  expect(pool([quiet, mixed])).toMatchObject({
    n: 8,
    recall: 0.5,
    accuracy: 0.75,
    repeat: 0.875,
    baseline: 0.125,
    brier: 0.25,
  });
});
