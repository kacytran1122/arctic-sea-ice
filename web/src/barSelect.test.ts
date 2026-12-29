import { describe, expect, it } from "vitest";
import { barSelect } from "./barSelect";

describe("barSelect", () => {
  it("offers one option per bar, in the order of the chart", () => {
    const html = barSelect("Month", ["Jan 2025", "Feb 2025"]);
    expect(html).toContain('<option value="0">Jan 2025</option><option value="1">Feb 2025</option>');
  });
  it("names the menu with a visible label", () => {
    expect(barSelect("Date", [])).toMatch(/^<label[^>]*>Date <select>/);
  });
});
