import { it, expect } from "vitest";
import { trialView, type Trial } from "./trial";
const stamp = new Date().toISOString();
const trade = { issued: stamp, size: 0.5, sides: [1, -1, 1, -1], symbol: "TTFG27.NYM", target: "2027-01-08" };
const ledger: Trial = { lock: "v", target: 252, members: {}, missed: [] };
const render = (t: Trial) => trialView({ trial252: t, checked: stamp, failed: false }, false, String);
it("counts dates, excludes pending results and only displays a verdict at completion", () => {
  expect(render(ledger)).toContain("0 / 252");
  const html = render({
    ...ledger,
    members: {
      a: { ...trade, net: [1, -2, 3, 4] },
      b: { ...trade, entry: 55, open: [2, 1, 0, 0] },
      c: trade,
    },
  });
  expect(html).toContain("1 / 252");
  expect(html).toContain("3 issued · 1 open · 1 queued");
  expect(html).toContain("€1.000");
  expect(html).toContain("€2.000");
  expect(html).not.toContain("Passed");
  const result = { checked: stamp, passed: [true, false, true, true], lower: [1, -1, 1, 1] };
  const full = render({
    ...ledger,
    final: result,
    members: Object.fromEntries(
      Array.from({ length: 252 }, (_, i) => [String(i), { ...trade, net: [1, -1, 1, 1] }]),
    ),
  });
  expect(full).toContain("Passed");
  expect(full).toContain("Inconclusive");
  expect(full).toContain("€252.000");
});
