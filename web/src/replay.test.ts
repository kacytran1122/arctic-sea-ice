import { expect, test } from "vitest";
import { improved, pool } from "./replay";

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

test("the detection gain must preserve probability and classification performance", () => {
  const a = pool([{ days: 10, n: 10, hits: 3, opens: 5, falseOpens: 1, repeatErrors: 2, squaredError: 2 }]);
  expect(improved(a, a)).toBe(false);
  expect(improved(a, { ...a, hits: 4 })).toBe(true);
  expect(improved(a, { ...a, hits: 4, accuracy: 0.6 })).toBe(false);
  expect(improved(a, { ...a, hits: 4, brier: 0.21 })).toBe(false);
});
