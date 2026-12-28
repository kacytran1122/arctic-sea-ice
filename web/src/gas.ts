import { byId, el, table } from "./dom";
type Score = { hits: number; calendar: number; n: number; wins: number; losses: number };
type Row = { target: string; actual: boolean; calendar: boolean; prediction: boolean };
type Report = {
  earlier: Score;
  selected: Score;
  latest: Score;
  added: Score;
  all: Score;
  rows: Row[];
  checks: { p: number; interval: [number, number]; replicated: boolean };
};
function bar(hits: number, n: number, ice: boolean) {
  const fill = el("i");
  fill.style.width = (100 * hits) / n + "%";
  return el(
    "div",
    { class: ice ? "gas-line with-ice" : "gas-line" },
    el("span", {}, ice ? "Calendar + ice" : "Calendar"),
    el("div", { "aria-hidden": "true" }, fill),
    el("strong", {}, Math.round((hits * 100) / n) + "%"),
    el("small", {}, hits + "/" + n),
  );
}
function pair(title: string, s: Score) {
  return el(
    "div",
    { class: "gas-pair" },
    el("h3", {}, title),
    bar(s.hits, s.n, true),
    bar(s.calendar, s.n, false),
  );
}
export async function showGas() {
  const res = await fetch("/gas-validation.json");
  if (!res.ok) throw Error("Missing replay");
  const d: Report = await res.json();
  if (d.rows.length !== 84 || d.added.n !== 60) throw Error("Incomplete replay");
  const { added, earlier, checks } = d;
  const extra = d.rows.filter((r) => r.target.slice(0, 4) < "2018" || r.target.startsWith("2026"));
  const tiles = extra.map((r) => {
    const result = r.prediction === r.calendar ? "same" : r.prediction === r.actual ? "fixed" : "lost";
    return el("i", { class: result, title: r.target.slice(0, 7) + " · " + result });
  });
  const legend = el(
    "div",
    { class: "gas-key" },
    el("span", {}, added.wins + " corrected"),
    el("span", {}, added.losses + " introduced"),
    el("span", {}, String(added.n - added.wins - added.losses) + " unchanged"),
  );
  byId("gas-bars").replaceChildren(
    pair("Original study · 2018–25", d.selected),
    pair("Added history · 1999–2017 + 2026", added),
  );
  byId("gas-changes").replaceChildren(
    el("h3", {}, "What ice changed · 60 months"),
    el("div", { class: "gas-tiles", "aria-hidden": "true" }, ...tiles),
    legend,
  );
  byId("gas-luck").textContent =
    "In 1999–2017, both scored " +
    earlier.hits +
    "/" +
    earlier.n +
    ". Shuffling ice years matched or beat the observed gain " +
    (checks.p * 100).toFixed(1) +
    "% of the time. The 95% bootstrap interval for the gain was " +
    checks.interval[0].toFixed(1) +
    " to +" +
    checks.interval[1].toFixed(1) +
    " percentage points.";
  const direction = (v: boolean) => (v ? "Up" : "Flat/down");
  byId("gas-audit").replaceChildren(
    table(
      "Accuracy by period",
      ["Period", "Calendar + ice", "Calendar"],
      [
        ["1999–2017", d.earlier],
        ["2018–25", d.selected],
        ["2026", d.latest],
        ["All", d.all],
      ].map(([label, s]) => {
        const v = s as Score;
        return [String(label), v.hits + "/" + v.n, v.calendar + "/" + v.n];
      }),
    ),
    table(
      "Gas direction by month",
      ["Month", "Calendar + ice", "Calendar", "Actual"],
      d.rows.map((r) => [
        r.target.slice(0, 7),
        direction(r.prediction),
        direction(r.calendar),
        direction(r.actual),
      ]),
    ),
  );
  byId("gas-status").textContent = checks.replicated
    ? "Evidence of an improvement"
    : "No added accuracy over the calendar.";
  byId("gas-body").hidden = false;
}
