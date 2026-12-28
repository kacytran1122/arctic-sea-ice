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

export async function showReplay() {
  const response = await fetch("/daily-backtest.json");
  if (!response.ok) throw Error("Replay unavailable");
  const history: Replay = await response.json();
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
