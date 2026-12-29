import { describe, expect, it } from "vitest";
import { liveCalls, type Status } from "./liveCalls";

const both = { base: false, ice: true };
const call = { issued: "2026-12-29T02:00Z", chart: "2026-12-21", directions: { 1: both, 3: both, 7: both, 14: both } };
const now = Date.parse("2026-12-29T03:00Z");
const status = (change: Partial<Status> = {}): Status => ({
  checked: "2026-12-29T02:00Z",
  failed: false,
  blocked: 0,
  calls: { "2026-12-28": call },
  scores: {},
  ...change,
});

describe("liveCalls", () => {
  it("waits for the first completed session", () => {
    expect(liveCalls(status({ calls: {} }), now)).toBe("Waiting for the first completed session.");
  });
  it("shows each model's direction and marks unscored calls as pending", () => {
    const html = liveCalls(status(), now);
    expect(html).toContain("Flat or down");
    expect(html).toContain("Up");
    expect(html.match(/Pending/g)).toHaveLength(4);
  });
  it("scores each model once an outcome settles", () => {
    const html = liveCalls(status({ scores: { "2026-12-28": { 1: { actual: true, end: "2026-12-29" } } } }), now);
    expect(html).toContain("0.0%, 0/1");
    expect(html).toContain("100.0%, 1/1");
  });
  it("says when the feed failed, the check is late or a price is under review", () => {
    expect(liveCalls(status({ failed: true }), now)).toContain("Feed unavailable");
    expect(liveCalls(status(), now + 40 * 3_600_000)).toContain("Check overdue");
    expect(liveCalls(status({ blocked: 1 }), now)).toContain("Price revision under review");
    expect(liveCalls(status(), now)).toContain("Checked");
  });
});
