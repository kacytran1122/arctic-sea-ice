import { expect, it } from "vitest";
import { livePaper, researchPaper } from "./paper";
const order = { symbol: "TTFG27.NYM", sides: [-1, 1, 1, -1] };
const sample = {
  asOf: "2026-12-28",
  cost: 0.12,
  reference: 66.748,
  missing: [],
  orders: { "2026-12-28": order },
};
it("separates orders, liquidation estimates and realized results", () => {
  const pending = livePaper(sample, false, String);
  expect(pending).toContain("1 queued");
  expect(pending).toContain("Entry · TBA");
  const book = {
    ...sample,
    orders: {
      "2026-12-28": { ...order, entry: 66, open: [-0.12, -0.12, -0.12, -0.12] },
      "2026-12-01": { ...order, entry: 70, net: [1.88, -2.12, -2.12, 1.88] },
    },
  };
  const html = livePaper(book, true, String);
  expect(html).toContain("1 open · 1 closed");
  expect(html).toContain("€0.120");
  expect(html).toContain("€1.880");
  expect(html).toContain("partial");
});
it("shows the historical cost and uncertainty", () => {
  expect(researchPaper()).toContain("€210.12");
  expect(researchPaper()).toContain("Every range includes zero");
});
