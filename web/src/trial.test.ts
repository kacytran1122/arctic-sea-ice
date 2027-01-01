import { it, expect } from "vitest";
import { checkpoints, trialView, type Trial } from "./trial";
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
it("locks each checkpoint to the first paired dates, even with a late price", () => {
  const rows = Array.from({ length: 252 }, (_, i) => ({ ...trade, net: [1, i, -1, 0] }));
  for (const [idx, n] of [30, 60, 90, 126, 252].entries()) {
    const partial = checkpoints(rows.slice(0, n - 1))[idx]!;
    expect(partial.count).toBe(n - 1);
    expect(partial.sample).toEqual([]);
    const saved = checkpoints(rows)[idx]!;
    expect(saved.sample).toEqual(rows.slice(0, n));
    const late = rows.map((v, i) => (i === n - 1 ? trade : v));
    expect(checkpoints(late)[idx]!.sample).toEqual([]);
    expect(checkpoints([{ ...trade, net: [1] }, ...rows])[idx]!.sample).toEqual([]);
  }
});
it("uses reference order, omits later profits and keeps the verdict hidden", () => {
  const members = Object.fromEntries(
    Array.from({ length: 31 }, (_, i) => [
      String(31 - i).padStart(2, "0"),
      { ...trade, net: [i ? 1 : 500, 0, 0, -1] },
    ]),
  );
  const html = render({ ...ledger, members });
  const first = html.split('id="score-30"')[1]!.split('id="score-60"')[0]!;
  expect(first).toContain("€30.000");
  expect(first).toContain("€1.000");
  expect(first).not.toContain("€530.000");
  expect(first).toContain("Interim results only");
  expect(first).not.toContain("Passed");
});
