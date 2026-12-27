import * as Plot from "@observablehq/plot";
import type { PastYear } from "../data";

/** What each method said beforehand, against what happened. */
export function record(years: PastYear[], strikeDays: number, width: number): SVGSVGElement | HTMLElement {
  const last = years.at(-1)!;
  const small = width < 520;
  const tallest = Math.max(110, ...years.flatMap((y) => [y.actual, y.trend, y.ridge])) + 2;
  return Plot.plot({
    width,
    height: small ? 280 : 340,
    marginLeft: 36,
    marginRight: small ? 14 : 106,
    marginTop: 24,
    x: { tickFormat: "d", ticks: small ? 5 : 10, label: null },
    y: { domain: [0, tallest], ticks: 5, grid: true, label: "Open days", labelArrow: "none" },
    marks: [
      Plot.ruleY([strikeDays], { stroke: "var(--ink-soft)", strokeDasharray: "2 4" }),
      Plot.text([strikeDays], {
        y: (d: number) => d,
        text: () => "contract pays below 60",
        frameAnchor: "left",
        dy: -8,
        dx: 4,
        fill: "var(--ink-soft)",
      }),
      Plot.ruleX(years, { x: "year", y1: "ridge", y2: "actual", stroke: "var(--ink-soft)", strokeOpacity: 0.35 }),
      Plot.lineY(years, { x: "year", y: "trend", stroke: "var(--trend)", strokeWidth: 2, strokeDasharray: "6 4" }),
      Plot.lineY(years, { x: "year", y: "ridge", stroke: "var(--ridge)", strokeWidth: 2 }),
      Plot.dot(years, { x: "year", y: "actual", r: 5, fill: "var(--open)", stroke: "var(--surface)", strokeWidth: 2 }),
      ...(small
        ? []
        : [
            Plot.text([last], { x: "year", y: "trend", text: () => "Trend line", dx: 12, dy: -7, textAnchor: "start", fill: "var(--ink)" }),
            Plot.text([last], { x: "year", y: "ridge", text: () => "Ice forecast", dx: 12, dy: 5, textAnchor: "start", fill: "var(--ink)" }),
            Plot.text([last], { x: "year", y: "actual", text: () => "What happened", dx: 12, dy: 6, textAnchor: "start", fill: "var(--ink)" }),
          ]),
      Plot.tip(
        years,
        Plot.pointerX({
          x: "year",
          y: "actual",
          title: (d: PastYear) =>
            `${d.year}\nWhat happened: ${d.actual} days\nIce forecast: ${Math.round(d.ridge)}\nTrend line: ${Math.round(d.trend)}`,
          fill: "var(--surface)",
          stroke: "var(--ink-soft)",
        }),
      ),
    ],
  });
}
