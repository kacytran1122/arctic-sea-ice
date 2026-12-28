import { byId, el, table } from "./dom";
type Comparison = { gain: number; wins: number; losses: number; interval: number[] };
type Run = { hits: number; calls: boolean[]; vsCalendar: Comparison };
type Pair = { name: string; plain: Run; ice: Run; extra: Comparison; passes: boolean };
type Report = { months: string[]; actual: boolean[]; calendar: boolean[]; baseline: number; results: Pair[] };
const signed = (n: number) => (n > 0 ? "+" : "") + n;
export async function showModels() {
  const res = await fetch("/gas-models.json");
  if (!res.ok) throw Error("Unavailable");
  const d: Report = await res.json();
  const n = d.months.length;
  if (n !== 69 || d.results.length !== 3) throw Error("Incomplete");
  const percent = (hits: number) => Math.round((100 * hits) / n) + "%";
  function bar(label: string, hits: number, kind: string) {
    const fill = el("i");
    fill.style.width = (100 * hits) / n + "%";
    const tick = el("i", { class: "calendar-mark" });
    tick.style.left = (100 * d.baseline) / n + "%";
    return el(
      "div",
      { class: "model-bar " + kind },
      el("span", {}, label),
      el("div", { "aria-hidden": "true" }, fill, tick),
      el("b", {}, percent(hits)),
      el("small", {}, hits + "/" + n),
    );
  }
  const chart = byId("model-chart");
  chart.replaceChildren(
    bar("Seasonality", d.baseline, "reference"),
    ...d.results.map((r) =>
      el(
        "div",
        { class: "model-pair" },
        el("h3", {}, r.name, el("span", {}, signed(r.extra.gain) + " correct calls with ice")),
        bar("Gas only", r.plain.hits, "alone"),
        bar("Gas + ice", r.ice.hits, "plus"),
      ),
    ),
  );
  const rows = d.results.flatMap((r) =>
    [
      ["Gas only vs calendar", r.plain.vsCalendar],
      ["Gas + ice vs calendar", r.ice.vsCalendar],
      ["Ice vs gas only", r.extra],
    ].map(([label, comparison]) => {
      const c = comparison as Comparison;
      return [r.name, String(label), signed(c.gain), c.interval.map((x) => x.toFixed(1)).join(" to ")];
    }),
  );
  byId("model-uncertainty").replaceChildren(
    table("Paired comparisons", ["Model", "Comparison", "Net hits", "95% range (pp)"], rows),
  );
  const dir = (v: boolean) => (v ? "Up" : "Flat/down");
  byId("model-calls").replaceChildren(
    table(
      "Monthly direction",
      ["Month", "Actual", "Calendar", ...d.results.flatMap((r) => [r.name, r.name + " + ice"])],
      d.months.map((month, i) => [
        month,
        dir(d.actual[i]!),
        dir(d.calendar[i]!),
        ...d.results.flatMap((r) => [dir(r.plain.calls[i]!), dir(r.ice.calls[i]!)]),
      ]),
    ),
  );
  byId("model-status").textContent = d.results.every((r) => r.extra.gain > 0 && r.ice.hits < d.baseline)
    ? "Seasonality won. Ice gains could be luck."
    : "Monthly direction · 69 calls";
  byId("model-body").hidden = false;
}
