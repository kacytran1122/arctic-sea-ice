import * as Plot from "@observablehq/plot";
import type { Season } from "../data";
import { seasonDay } from "../format";

const LAST_DAY = 183;
const MONTHS = [
  { name: "Jun", start: 0 },
  { name: "Jul", start: 30 },
  { name: "Aug", start: 61 },
  { name: "Sep", start: 92 },
  { name: "Oct", start: 122 },
  { name: "Nov", start: 153 },
];

/** One row per summer. Blue is every day the route was open. */
export function calendar(
  seasons: Season[],
  selected: number,
  size: { width: number; height: number },
  onPick: (year: number) => void,
): SVGSVGElement | HTMLElement {
  const spells = seasons.flatMap((s) =>
    s.spells.map(([from, to]) => ({ year: s.year, from: seasonDay(from), to: seasonDay(to) + 1 })),
  );
  const chosen = seasons.filter((s) => s.year === selected);
  const chart = Plot.plot({
    ...size,
    marginLeft: 40,
    marginRight: 34,
    marginTop: 22,
    marginBottom: 4,
    x: { domain: [0, LAST_DAY], axis: null },
    y: { type: "band", domain: seasons.map((s) => s.year), padding: 0.12, axis: null },
    marks: [
      Plot.barX(seasons, { x1: 0, x2: LAST_DAY, y: "year", fill: "var(--closed)" }),
      Plot.barX(spells, { x1: "from", x2: "to", y: "year", fill: "var(--open)" }),
      Plot.ruleX(MONTHS.slice(1), { x: "start", stroke: "var(--surface)", strokeOpacity: 0.7 }),
      Plot.text(MONTHS, {
        x: (m: { start: number }) => m.start + 15,
        text: "name",
        frameAnchor: "top",
        dy: -14,
        fill: "var(--ink-soft)",
      }),
      Plot.text(
        seasons.filter((s) => s.year % 10 === 0 && Math.abs(s.year - selected) > 2),
        { x: 0, y: "year", text: (s: Season) => `${s.year}`, textAnchor: "end", dx: -6, fill: "var(--ink-soft)" },
      ),
      Plot.barX(chosen, { x1: 0, x2: LAST_DAY, y: "year", stroke: "var(--course)", strokeWidth: 2, inset: -1.5 }),
      Plot.text(chosen, {
        x: 0,
        y: "year",
        text: (s: Season) => `${s.year}`,
        textAnchor: "end",
        dx: -6,
        fontWeight: 700,
        fill: "var(--ink)",
      }),
      Plot.text(chosen, {
        x: LAST_DAY,
        y: "year",
        text: (s: Season) => `${s.openDays}`,
        textAnchor: "start",
        dx: 7,
        fontWeight: 700,
        fill: "var(--ink)",
      }),
    ],
  });
  const pick = (event: PointerEvent): void => {
    const box = chart.getBoundingClientRect();
    const top = 22;
    const share = (event.clientY - box.top - top) / (box.height - top - 4);
    const row = Math.min(seasons.length - 1, Math.max(0, Math.floor(share * seasons.length)));
    onPick(seasons[row]!.year);
  };
  chart.addEventListener("pointerdown", (event) => pick(event as PointerEvent));
  chart.addEventListener("pointermove", (event) => {
    if ((event as PointerEvent).pointerType === "mouse") pick(event as PointerEvent);
  });
  return chart;
}
