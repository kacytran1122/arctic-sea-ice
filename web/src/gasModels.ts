import prices from "./gasPrices.json";
import "./gasChart.css";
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
const fmt = (x: number) => (x > 0 ? "+" : "") + x.toFixed(1);
function draw(d: Report, blended: boolean) {
  const n = d.months.length;
  const percent = (v: number) => ((100 * v) / n).toFixed(1) + "%";
  const chart = byId("model-chart");
  const info = el("div", { class: "month-info", "aria-live": "polite" });
  const grid = el("div", { class: "month-grid" });
  const caption = el("div", { class: "month-key" });
  const base = el(
    "div",
    { class: "base-line" },
    el("strong", {}, "Direction accuracy"),
    el("span", {}, "Seasonality  " + percent(d.baseline) + " · " + d.baseline + "/" + n),
  );
  const head = el(
    "div",
    { class: "effect headings" },
    el("span", {}, "Model"),
    el("span", {}, "No ice"),
    el("span", {}, "With ice"),
    el("span", {}, "Ice effect"),
    el("span", {}, "95% interval · pp"),
  );
  const rows = d.results.map((r, index) => {
    const gain = (100 * r.extra.gain) / n;
    const lo = r.extra.interval[0]!,
      hi = r.extra.interval[1]!;
    const range = el("span", {
      class: "range",
      "aria-label": "95% interval " + fmt(lo) + " to " + fmt(hi) + " points",
    });
    const line = el("i"),
      mark = el("b");
    line.style.left = (lo + 30) / 0.6 + "%";
    line.style.width = (hi - lo) / 0.6 + "%";
    mark.style.left = (gain + 30) / 0.6 + "%";
    range.append(line, mark);
    const score = (v: number) => el("span", {}, percent(v), el("small", {}, v + "/" + n));
    const btn = el(
      "button",
      { class: "effect", type: "button", "aria-pressed": String(index === 0) },
      el("strong", {}, r.name),
      score(r.plain.hits),
      score(r.ice.hits),
      el("span", {}, fmt(gain) + " pp"),
      range,
    );
    btn.onclick = () => select(index);
    return btn;
  });
  let active = n - 1;
  function select(index: number) {
    const r = d.results[index]!;
    rows.forEach((b, i) => b.setAttribute("aria-pressed", String(i === index)));
    caption.replaceChildren(
      el("strong", {}, r.name),
      el("span", { class: "help" }, r.extra.wins + " helped"),
      el("span", { class: "hurt" }, r.extra.losses + " hurt"),
      el("span", {}, n - r.extra.wins - r.extra.losses + " unchanged"),
    );
    grid.replaceChildren();
    const cells: HTMLElement[] = [];
    const dir = (v: boolean) => (v ? "↑ Up" : "↘ Flat/down");
    function inspect(i: number) {
      active = i;
      cells.forEach((b, j) => b.setAttribute("aria-pressed", String(j === i)));
      const m = d.months[i]!,
        [a, b] = prices[m as keyof typeof prices] as [number, number];
      const call = (s: string, v: boolean) =>
        el(
          "span",
          {},
          s,
          el("b", { class: v === d.actual[i] ? "help" : "hurt" }, dir(v) + (v === d.actual[i] ? " ✓" : " ×")),
        );
      info.replaceChildren(
        el(
          "span",
          {},
          m + " · $/MMBtu",
          el("b", {}, a.toFixed(3) + " → " + b.toFixed(3) + " (" + fmt((b / a - 1) * 100) + "%)"),
        ),
        call("Season", d.calendar[i]!),
        call("No ice", r.plain.calls[i]!),
        call("With ice", r.ice.calls[i]!),
      );
    }
    for (const [j, label] of ["Aug", "Sep", "Oct"].entries()) {
      grid.append(el("span", {}, label));
      for (let i = j; i < n; i += 3) {
        const change = r.plain.calls[i] === r.ice.calls[i] ? 0 : r.ice.calls[i] === d.actual[i] ? 1 : -1;
        const desc = d.months[i] + " · " + (change === 1 ? "ice helped" : change ? "ice hurt" : "unchanged");
        const b = el(
          "button",
          {
            type: "button",
            class: change === 1 ? "win-cell" : change ? "loss-cell" : "",
            "aria-label": desc,
            title: desc,
          },
          change === 1 ? "+" : change ? "−" : "",
        );
        b.onclick = () => inspect(i);
        cells[i] = b;
        grid.append(b);
      }
    }
    grid.append(el("span"));
    for (let i = 0; i < n; i += 3) grid.append(el("span", {}, i % 6 ? "" : "’" + d.months[i]!.slice(2, 4)));
    inspect(active);
    requestAnimationFrame(() => {
      grid.scrollLeft = Math.max(0, cells[active]!.offsetLeft - grid.offsetLeft - grid.clientWidth / 2);
    });
  }
  chart.replaceChildren(
    base,
    head,
    ...rows,
    el(
      "div",
      { class: "effect ice-scale" },
      el("span", {}, "95% interval · percentage points (pp)"),
      el("span", {}, el("i", {}, "−30"), el("i", {}, "0"), el("i", {}, "+30")),
    ),
    caption,
    grid,
    info,
  );
  select(0);
  const comparisons = d.results.flatMap((r) =>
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
      comparisons,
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
  byId("model-status").textContent = blended
    ? "No clear ice advantage. Ridge led without ice."
    : "Seasonality beat all three models. Ice gains could be luck.";
}
