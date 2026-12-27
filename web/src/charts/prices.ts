import * as Plot from "@observablehq/plot";
import type { Price } from "../data";
import { roughDollars } from "../format";

export interface PriceRow {
  label: string;
  price: Price;
}

/** Each price as a dot, with a line for the range it could plausibly be. */
export function prices(rows: PriceRow[], width: number): SVGSVGElement | HTMLElement {
  const top = Math.max(...rows.map((r) => r.price.high));
  return Plot.plot({
    width,
    height: 40 + rows.length * 74,
    marginLeft: 6,
    marginRight: 20,
    marginTop: 8,
    marginBottom: 32,
    x: { domain: [0, top * 1.04], ticks: width < 520 ? 3 : 6, tickFormat: (d: number) => (d ? `$${d / 1000}k` : "$0"), label: null, grid: true },
    y: { type: "band", domain: rows.map((r) => r.label), axis: null },
    marks: [
      Plot.ruleY(rows, {
        x1: (r: PriceRow) => r.price.low,
        x2: (r: PriceRow) => r.price.high,
        y: "label",
        stroke: "var(--open)",
        strokeOpacity: 0.35,
        strokeWidth: 8,
        strokeLinecap: "round",
        dy: 14,
      }),
      Plot.dot(rows, {
        x: (r: PriceRow) => r.price.expected,
        y: "label",
        r: 8,
        fill: "var(--open)",
        stroke: "var(--surface)",
        strokeWidth: 2,
        dy: 14,
      }),
      Plot.text(rows, {
        x: 0,
        y: "label",
        text: (r: PriceRow) => `${r.label}: ${roughDollars(r.price.expected)}`,
        textAnchor: "start",
        dy: -12,
        dx: 2,
        fontSize: 15,
        fontWeight: 600,
        fill: "var(--ink)",
      }),
    ],
  });
}
