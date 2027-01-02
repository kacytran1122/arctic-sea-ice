import { describe, expect, it } from "vitest";
import results from "../data/daily-ttf.json";
import arctic from "../data/extended-ttf.json";
import original from "../data/dated-ttf.json";
import recent from "../data/route-2026-ttf.json";
import route from "../data/route-ttf.json";
import { gain, HORIZONS, passes, position, SCALE, signed, verdict, yearlyExtra, type Result } from "./accuracy";

const result = (base: number, ice: number, p: number): Result => ({ n: 1000, base, ice, p, years: {} });

describe("position", () => {
  it("puts the ends of the scale at the edges of the track", () => {
    expect(position(SCALE.low)).toBe(0);
    expect(position(SCALE.high)).toBe(100);
  });
  it("keeps values beyond the scale on the track", () => {
    expect(position(0)).toBe(0);
    expect(position(100)).toBe(100);
  });
  it("leaves room for every daily and monthly score", () => {
    const daily = HORIZONS.flatMap((h) => Object.values(results[h].years));
    const shares = [...daily, route, recent, arctic, original].flatMap((s) => [(100 * s.base) / s.n, (100 * s.ice) / s.n]);
    expect(Math.min(...shares)).toBeGreaterThan(SCALE.low);
    expect(Math.max(...shares)).toBeLessThan(SCALE.high);
  });
});

describe("signed", () => {
  it("marks gains with a plus and losses with a true minus sign", () => {
    expect(signed(1.55, 1)).toBe("+1.6");
    expect(signed(-0.51, 1)).toBe("−0.5");
  });
  it("shows no sign when the value rounds to zero", () => {
    expect(signed(-0.04, 1)).toBe("0.0");
    expect(signed(0)).toBe("0");
  });
});

describe("passes", () => {
  it("needs both a gain and a p value under the four-test cutoff", () => {
    expect(passes(result(500, 560, 0.01))).toBe(true);
    expect(passes(result(500, 560, 0.0125))).toBe(false);
    expect(passes(result(560, 500, 0.001))).toBe(false);
  });
});

describe("gain", () => {
  it("is the change in accuracy in percentage points", () => {
    expect(gain({ n: 200, base: 100, ice: 104 })).toBeCloseTo(2);
  });
});

describe("verdict", () => {
  it("says there is no edge when nothing passes", () => {
    const words = verdict([result(533, 535, 0.4), result(568, 563, 0.6)]);
    expect(words.title).toBe("No clear edge at any horizon.");
    expect(words.note).toContain("−0.5 to +0.2 points");
  });
  it("counts the horizons that pass", () => {
    expect(verdict([result(500, 560, 0.001), result(500, 501, 0.4)]).title).toBe("A clear edge at 1 of 2 horizons.");
  });
  it("matches the published study", () => {
    const words = verdict(HORIZONS.map((h) => results[h]));
    expect(words.title).toBe("No clear edge at any horizon.");
    expect(words.note).toContain("−0.5 to +1.6 points");
  });
});

describe("yearlyExtra", () => {
  it("adds up to the difference over the whole study", () => {
    for (const h of HORIZONS) {
      const total = yearlyExtra(results[h]).reduce((sum, y) => sum + y.extra, 0);
      expect(total).toBe(results[h].ice - results[h].base);
    }
  });
});
