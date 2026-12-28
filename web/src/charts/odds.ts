import * as Plot from "@observablehq/plot";
import { seasonDate } from "../format";
import type { DayOdds } from "../odds";

/** Shares its left and right margins with the calendar below, so the days line up. */
export function oddsChart(odds: DayOdds[], best: DayOdds, width: number): SVGSVGElement | HTMLElement {
  return Plot.plot({
    width,
    height: 84,
    marginLeft: 40,
    marginRight: 34,
    marginTop: 22,
    marginBottom: 1,
    x: { domain: [0, odds.length], axis: null },
    y: { domain: [0, best.summers], axis: null },
    marks: [
      Plot.areaY(odds, { x: "day", y: "open", curve: "step", fill: "var(--ice-2)" }),
      Plot.lineY(odds, { x: "day", y: "open", curve: "step", stroke: "var(--open)", strokeWidth: 1.5 }),
      Plot.ruleY([0], { stroke: "var(--line)" }),
      Plot.dot([best], { x: "day", y: "open", r: 4.5, fill: "var(--course)", stroke: "var(--surface)", strokeWidth: 2 }),
      Plot.text([best], {
        x: "day",
        y: "open",
        text: (o: DayOdds) => `${o.open} of ${o.summers}`,
        dy: -13,
        fontWeight: 700,
        fill: "var(--ink)",
      }),
      Plot.tip(
        odds,
        Plot.pointerX({
          x: "day",
          y: "open",
          title: (o: DayOdds) => `${seasonDate(o.day)}\nOpen in ${o.open} of ${o.summers} summers`,
          fill: "var(--surface)",
          stroke: "var(--ink-soft)",
          fontSize: 13,
        }),
      ),
    ],
  });
}
