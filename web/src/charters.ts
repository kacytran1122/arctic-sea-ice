import { byId, el, table } from "./dom";
type Row = { lead: number; model: "original" | "trend"; annual: number[]; hits: number; adjusted: number };
type Study = { years: number[]; up: number; flatDown: number; baseline: number; results: Row[] };
function cell(n: number) {
  const bar = el("i", { "aria-hidden": "true" });
  bar.style.width = (100 * n) / 21 + "%";
  return el("td", {}, el("span", {}, String(n)), el("div", {}, bar));
}
export async function showCharters() {
  const response = await fetch("/charters.json");
  if (!response.ok) throw Error("Unavailable");
  const data: Study = await response.json();
  const { years, results, baseline } = data;
  if (results.length !== 8 || years.length !== 7) throw Error("Incomplete");
  const best = Math.max(...results.map((r) => r.hits));
  const grid = el(
    "table",
    {},
    el("caption", {}, "Correct monthly calls out of 21"),
    el(
      "thead",
      {},
      el(
        "tr",
        {},
        ...["Ice forecast", "Original", "Ice trend", "Baseline"].map((t) => el("th", { scope: "col" }, t)),
      ),
    ),
  );
  const body = el("tbody");
  for (const lead of [1, 3, 7, 14]) {
    const score = (model: string) => results.find((r) => r.lead === lead && r.model === model)!.hits;
    body.append(
      el(
        "tr",
        {},
        el("th", { scope: "row" }, lead === 1 ? "1 day" : lead + " days"),
        cell(score("original")),
        cell(score("trend")),
        cell(baseline),
      ),
    );
  }
  grid.append(body);
  byId("charter-grid").replaceChildren(grid);
  byId("charter-years").replaceChildren(
    table(
      "Correct calls by summer",
      ["Days", "Model", ...years.map(String), "Adjusted p"],
      results.map((r) => [
        String(r.lead),
        r.model === "original" ? "Original" : "Ice trend",
        ...r.annual.map(String),
        r.adjusted.toFixed(3),
      ]),
    ),
  );
  byId("charter-title").textContent =
    best <= baseline ? "Ice forecasts didn’t improve rate predictions" : "Some calls beat the baseline";
  byId("conclusion").replaceChildren(
    "The best ice forecast got ",
    el("strong", {}, best + " of 21"),
    " months right. Always predicting " +
      (data.up >= data.flatDown ? "a rise" : "flat or lower rates") +
      " got ",
    el("strong", {}, baseline + " of 21"),
    " right.",
  );
  byId("charter-body").hidden = false;
}
