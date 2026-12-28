import * as Plot from "@observablehq/plot";
import type { PriceLink } from "../data";
import { PRICE_LABEL } from "../words";

const ROW = 66;
const DROP = 13; // the marks sit under their label

/** One row per price. The grey band is where a link could be luck. */
export function priceLinks(links: PriceLink[], width: number): SVGSVGElement | HTMLElement {
  const label = (l: PriceLink): string => PRICE_LABEL[l.name];
  return Plot.plot({
    width,
    height: 34 + links.length * ROW,
    marginLeft: 10,
    marginRight: 10,
    marginTop: 4,
    marginBottom: 30,
    x: {
      domain: [-1, 1],
      ticks: [-1, 0, 1],
      tickSize: 0,
      tickFormat: () => "",
      label: null,
    },
    y: { type: "band", domain: links.map(label), axis: null },
    marks: [
      Plot.barX(links, {
        x1: -1,
        x2: "needed",
        y: label,
        fill: "var(--closed)",
        insetTop: ROW / 2 + DROP - 13,
        insetBottom: ROW / 2 - DROP - 13,
      }),
      Plot.ruleY(links, { x1: "needed", x2: 1, y: label, dy: DROP, stroke: "var(--line)" }),
      Plot.ruleX([0], { stroke: "var(--ink-soft)", strokeOpacity: 0.5 }),
      Plot.dot(links, {
        x: (l: PriceLink) => l.forecast.july.link,
        y: label,
        dy: DROP,
        r: 6,
        fill: "var(--surface)",
        stroke: "var(--ridge)",
        strokeWidth: 2.5,
      }),
      Plot.dot(links, { x: "link", y: label, dy: DROP, r: 8, fill: "var(--open)", stroke: "var(--surface)", strokeWidth: 2 }),
      Plot.text(links, {
        x: -1,
        y: label,
        text: label,
        textAnchor: "start",
        dy: -14,
        fontSize: 15,
        fontWeight: 600,
        fill: "var(--ink)",
      }),
      Plot.text(links, {
        x: 1,
        y: label,
        text: (l: PriceLink) => `${l.summers} summers`,
        textAnchor: "end",
        dy: -14,
        fontSize: 13,
        fill: "var(--ink-soft)",
      }),
      Plot.text(["No link"], { x: 0, frameAnchor: "bottom", dy: 22, fontSize: 13, fill: "var(--ink-soft)" }),
      Plot.text(["Opposite way"], { frameAnchor: "bottom-left", dy: 22, fontSize: 13, fill: "var(--ink-soft)" }),
      Plot.text(["Moves with the ice"], { frameAnchor: "bottom-right", dy: 22, fontSize: 13, fill: "var(--ink-soft)" }),
      Plot.tip(
        links,
        Plot.pointer({
          x: "link",
          y: label,
          dy: DROP,
          title: (l: PriceLink) =>
            `${label(l)}\nReal season: ${l.link.toFixed(2)}\nJune 1 forecast: ${l.forecast.june.link.toFixed(2)}\nJuly 1 forecast: ${l.forecast.july.link.toFixed(2)}\nLuck stops at ${l.needed.toFixed(2)}`,
          fill: "var(--surface)",
          stroke: "var(--ink-soft)",
          fontSize: 13,
        }),
      ),
    ],
  });
}
