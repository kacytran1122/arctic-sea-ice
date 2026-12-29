import { describe, expect, it } from "vitest";
import { accuracyRows } from "./accuracyTable";

const row = { label: "1 trading day", n: 1000, base: 500, ice: 501, p: 0.4384 };

describe("accuracyRows", () => {
  it("shows both scores, the change and the p value", () => {
    const html = accuracyRows([row]);
    for (const text of ["1,000 forecasts", "50.0%", "50.1%", "+0.1", "+1 call<", "0.438"]) expect(html).toContain(text);
  });
  it("marks a loss with a true minus sign and the loss style", () => {
    const html = accuracyRows([{ ...row, ice: 490 }]);
    expect(html).toContain("−1.0");
    expect(html).toContain("−10 calls");
    expect(html).toContain('class="ac-down"');
  });
  it("shows a dash where the luck test does not apply", () => {
    expect(accuracyRows([{ ...row, p: null }])).toContain(">—</td>");
  });
  it("hides the picture from screen readers, since the numbers sit beside it", () => {
    expect(accuracyRows([row])).toMatch(/<td class="ac-cell" aria-hidden="true">/);
  });
});
