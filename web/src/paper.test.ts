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

it("reports stops independently of the unscaled book", () => {
  const risk = {
    size: 0.25,
    distance: 4,
    entry: 51,
    seen: ["2026-12-29"],
    positions: [
      { trigger: "2026-12-30", open: -1.03 },
      { exit: "2026-12-31", trigger: "2026-12-30", net: -1.53 },
      { open: 1.4 },
      {},
    ],
  };
  const book = { ...sample, orders: { "2026-12-28": { ...order, risk } } };
  const html = livePaper(book, false, String);
  expect(html).toContain("Exit next");
  expect(html).toContain("Stopped");
  expect(html).toContain("€1.530");
  expect(html).toContain("55.000");
  expect(html).toContain("47.000");
  expect(livePaper(book, true, String)).not.toContain("€1.530");
});
it("keeps no-stop results separate from full-size P&L", () => {
  const sized = { ...order, net: [2, -2, -2, 2], sizing: { size: 0.25, net: [0.5, -0.5, -0.5, 0.5] } };
  const html = livePaper({ ...sample, orders: { "2026-12-28": sized } }, false, String);
  expect(html).toContain("€0.500");
  expect(html).toContain("€2.000");
  expect(html).toContain("0.250 MWh");
  expect(researchPaper()).toContain("3 of 7 years");
});
it("distinguishes the earlier feeds from an independent holdout", () => {
  const html = researchPaper();
  expect(html).toContain("ICE · 232 trades");
  expect(html).toContain("NYMEX · 245 trades");
  expect(html).toContain("Neither is an independent test");
  expect(html).toContain("€31.28");
});
