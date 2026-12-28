import { byId, el, table } from "./dom";
type Comparison = { gain: number; wins: number; losses: number; interval: number[] };
type Run = { hits: number; calls: boolean[]; vsCalendar: Comparison };
type Pair = { name: string; plain: Run; ice: Run; extra: Comparison; passes: boolean };
type Report = { months: string[]; actual: boolean[]; calendar: boolean[]; baseline: number; results: Pair[] };
const signed = (n: number) => (n > 0 ? "+" : "") + n;
export async function showModels() {
  const buttons = document.querySelectorAll<HTMLButtonElement>("#model-mode button");
  const saved = new Map<string, Report>();
  async function load(mode: string) {
    const blended = mode === "blend";
    const file = blended ? "gas-blends" : "gas-models";
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.value === mode)));
    byId("model-chart").hidden = true;
    byId("model-status").textContent = "Comparing 23 summers…";
    try {
      if (!saved.has(file)) {
        const res = await fetch("/" + file + ".json");
        if (!res.ok) throw Error("Unavailable");
        const report: Report = await res.json();
        if (report.months.length !== 69 || report.results.length !== 3) throw Error("Incomplete");
        saved.set(file, report);
      }
      const d = saved.get(file)!;
      if (byId("model-mode").querySelector<HTMLButtonElement>("[aria-pressed=true]")?.value !== mode) return;
      draw(d, blended);
      byId<HTMLAnchorElement>("model-rules").href =
        "https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/" + file + ".md";
      byId<HTMLAnchorElement>("model-file").href = "/" + file + ".json";
      byId("model-chart").hidden = false;
      byId("model-body").hidden = false;
    } catch {
      if (byId("model-mode").querySelector<HTMLButtonElement>("[aria-pressed=true]")?.value === mode) {
        byId("model-body").hidden = true;
        byId("model-status").textContent = "Model comparison unavailable. Refresh to retry.";
      }
    }
  }
  buttons.forEach((b) => (b.onclick = () => void load(b.value)));
  await load("blend");
}
function draw(d: Report, blended: boolean) {
  const n = d.months.length;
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
        el(
          "h3",
          {},
          r.name,
          el(
            "span",
            {},
            r.extra.gain === 0
              ? "Ice · no change"
              : "Ice · " + signed(r.extra.gain) + " " + (Math.abs(r.extra.gain) === 1 ? "hit" : "hits"),
          ),
        ),
        bar("Without ice", r.plain.hits, "alone"),
        bar("With ice", r.ice.hits, "plus"),
      ),
    ),
  );
  const rows = d.results.flatMap((r) =>
    [
      ["No ice vs calendar", r.plain.vsCalendar],
      ["With ice vs calendar", r.ice.vsCalendar],
      ["With vs without ice", r.extra],
    ].map(([label, comparison]) => {
      const c = comparison as Comparison;
      return [
        r.name,
        String(label),
        String(c.wins),
        String(c.losses),
        signed(c.gain),
        c.interval.map((x) => x.toFixed(1)).join(" to "),
      ];
    }),
  );
  byId("model-uncertainty").replaceChildren(
    table(
      "Paired comparisons",
      ["Model", "Comparison", "Wins", "Losses", "Net hits", "95% range (pp)"],
      rows,
    ),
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
  const best = d.results
    .flatMap((r) => [
      { name: r.name + " without ice", hits: r.plain.hits },
      { name: r.name + " with ice", hits: r.ice.hits },
    ])
    .sort((a, b) => b.hits - a.hits)[0]!;
  byId("model-status").textContent = blended
    ? best.name + " led at " + percent(best.hits) + ". The gain could be luck."
    : "Seasonality won. Ice gains could be luck.";
}
