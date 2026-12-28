import { byId, el, table } from "./dom";

type Counts = {
  days: number;
  n: number;
  opens: number;
  hits: number;
  falseOpens: number;
  repeatErrors: number;
  squaredError: number;
};
type Replay = Record<string, Record<"year" | "season", Record<number, Counts>>>;
const pct = (v: number) => (100 * v).toFixed(1) + "%";

export function pool(rows: Counts[]) {
  const sum = (k: keyof Counts) => rows.reduce((s, row) => s + row[k], 0);
  const n = sum("n"),
    opens = sum("opens"),
    hits = sum("hits"),
    falseOpens = sum("falseOpens");
  return {
    n,
    opens,
    hits,
    falseOpens,
    days: sum("days"),
    accuracy: 1 - (opens - hits + falseOpens) / n,
    repeat: 1 - sum("repeatErrors") / n,
    recall: opens ? hits / opens : null,
    brier: sum("squaredError") / n,
    baseline: sum("repeatErrors") / n,
  };
}

type Variant = { years: Replay; ranges: Record<number, [number, number]> };
type Metrics = ReturnType<typeof pool>;
const signed = (n: number) => (n > 0 ? "+" + n : String(n));
const points = (x: number) => signed(Number((x * 100).toFixed(1)));
export function improved(a: Metrics, b: Metrics) {
  return b.hits > a.hits && b.accuracy >= a.accuracy && b.brier <= a.brier;
}
function pairedChart(a: Metrics, b: Metrics, label: string) {
  function line(name: string, r: Metrics) {
    const fill = el("i", {});
    fill.style.width = pct(r.recall ?? 0);
    return el(
      "div",
      { class: "pairLine" },
      el("span", {}, name),
      el("span", { class: "meter" }, fill),
      el("b", {}, r.recall === null ? "—" : pct(r.recall)),
    );
  }
  return el(
    "div",
    { class: "pairItem" },
    el("b", {}, label),
    line("Current", a),
    line("Ice trend", b),
    el(
      "span",
      {},
      signed(b.hits - a.hits) + " detected · " + signed(b.falseOpens - a.falseOpens) + " false alarms",
    ),
  );
}
function metrics(label: string, name: string, r: Metrics) {
  const calls = r.hits + r.falseOpens;
  return [
    label,
    name,
    String(r.hits),
    String(r.opens - r.hits),
    String(r.falseOpens),
    calls ? pct(r.hits / calls) : "—",
    pct(r.accuracy),
    r.brier.toFixed(5),
  ];
}
function compare(
  historyForRanges: Replay,
  current: (Metrics & { label: string })[],
  test: Variant,
  keys: string[],
  group: "season" | "year",
) {
  const pairs = current.map((a, i) => {
    const lead = [1, 3, 7, 14][i]!;
    const b = pool(keys.map((y) => test.years[y]![group][lead]!));
    return { a, b, lead };
  });
  byId("paired").replaceChildren(...pairs.map(({ a, b }) => pairedChart(a, b, a.label)));
  const wins = pairs.filter(({ a, b }) => improved(a, b)).length;
  const overall = keys.length === 20 && group === "season";
  byId("verdict").textContent = !current[0]!.opens
    ? "No open days in this selection. Detection rates are undefined."
    : (overall ? "Registered test" : "Selected dates") +
      " · " +
      wins +
      " of 4 leads detected more open days while matching or improving accuracy and probability error.";
  byId("paired-metrics").replaceChildren(
    table(
      "Current and experimental forecasts",
      ["Lead", "Model", "Detected", "Missed", "False opens", "Precision", "Accuracy", "Brier"],
      pairs.flatMap(({ a, b }) => [metrics(a.label, "Current", a), metrics(a.label, "Ice trend", b)]),
    ),
  );
  byId("uncertainty").replaceChildren(
    el("h3", {}, "Detection gains · June–November 2006–2025"),
    table(
      "Full seasonal test, percentage points",
      ["Lead", "Gain (pp)", "95% range (pp)"],
      pairs.map(({ a, lead }) => {
        const [low, high] = test.ranges[lead]!;
        const recall = (rows: Replay) => pool(Object.values(rows).map((v) => v.season[lead]!)).recall!;
        return [
          a.label,
          points(recall(test.years) - recall(historyForRanges)),
          points(low) + " to " + points(high),
        ];
      }),
    ),
  );
}

export async function showReplay() {
  const response = await fetch("/daily-backtest.json");
  if (!response.ok) throw Error("Replay unavailable");
  const history: Replay = await response.json();
  const experiment: Variant | null = await fetch("/ice-trend.json")
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
  const year = byId<HTMLSelectElement>("test-year"),
    period = byId<HTMLSelectElement>("test-period");
  for (const y of Object.keys(history).sort().reverse()) year.add(new Option(y, y));
  function draw() {
    const group = period.value === "season" ? "season" : "year";
    const years = Object.entries(history).filter(([y]) => year.value === "all" || y === year.value);
    const results = [1, 3, 7, 14].map((h) => ({
      label: h + (h === 1 ? " day" : " days"),
      ...pool(years.map(([, v]) => v[group][h]!)),
    }));
    if (experiment)
      compare(
        history,
        results,
        experiment,
        years.map(([y]) => y),
        group,
      );
    else byId("paired").textContent = "Comparison unavailable. Reload to retry.";
    const first = results[0]!;
    byId("sample").textContent =
      "Historical replay · " +
      first.n.toLocaleString("en-US") +
      " of " +
      first.days.toLocaleString("en-US") +
      " dates per lead · " +
      first.opens +
      " open days · Two-day reporting lag";
    byId("comparison").replaceChildren(
      ...results.map((r) => {
        const bar = el("span", { class: "track" }, el("i", {}), el("b", {}));
        (bar.firstChild as HTMLElement).style.width = pct(r.accuracy);
        (bar.lastChild as HTMLElement).style.left = pct(r.repeat);
        return el(
          "article",
          {},
          el("h3", {}, r.label),
          el("strong", {}, pct(r.accuracy)),
          " correct",
          bar,
          el("div", {}, "Repeat ", el("b", {}, pct(r.repeat))),
          el("div", {}, "Open days detected ", el("b", {}, r.recall === null ? "—" : pct(r.recall))),
        );
      }),
    );
    const wins = results.filter((r) => r.accuracy > r.repeat).map((r) => r.label);
    byId("finding").textContent = wins.length
      ? "The model made more correct open or closed calls than repeating the last observation at " +
        wins.join(", ") +
        "."
      : "Repeating the last observation matched or beat the model’s accuracy at every lead.";
    const better = results.filter((r) => r.brier < r.baseline).map((r) => r.label);
    byId("finding").append(
      better.length
        ? " Probability error was lower at " + better.join(", ") + "."
        : " Probability error was never lower than the repeat forecast.",
    );
    byId("brier").replaceChildren(
      table(
        "Historical probability scores",
        ["Lead", "Model Brier", "Repeat Brier", "Detected", "Missed", "False opens"],
        results.map((r) => [
          r.label,
          r.brier.toFixed(5),
          r.baseline.toFixed(5),
          String(r.hits),
          String(r.opens - r.hits),
          String(r.falseOpens),
        ]),
      ),
    );
    byId("base-rate").textContent =
      "Always predicting closed would be correct on " +
      pct(1 - first.opens / first.n) +
      " of these dates. Open days detected measures how often the forecast caught an actual open day.";
  }
  year.onchange = period.onchange = draw;
  draw();
}
