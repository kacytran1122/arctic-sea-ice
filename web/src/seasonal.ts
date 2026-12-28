import { byId, el, table } from "./dom";
type Score = { hits: number; correct: boolean[] };
type Result = Score & {
  model: string;
  lead: number;
  gain: number;
  wins: number;
  losses: number;
  adjusted: number;
  asGood: number;
  allHits: number;
};
type Panel = Score & { results: Result[]; heldOutHits: number };
const delta = (n: number) => (n > 0 ? "+" + n : n === 0 ? "Tie" : String(n));
function track(row: Score, targets: string[], base?: number) {
  const diff = row.hits - (base ?? row.hits);
  return el(
    "td",
    {},
    el(
      "div",
      { class: "season-track" },
      el("strong", {}, String(row.hits)),
      el(
        "div",
        { class: "tiles", "aria-hidden": "true" },
        ...row.correct.map((hit, i) =>
          el("i", { class: hit ? "right" : "wrong", title: targets[i] + (hit ? " correct" : " missed") }),
        ),
      ),
      el("span", { class: diff > 0 ? "positive" : "difference" }, base === undefined ? "" : delta(diff)),
    ),
  );
}
export async function seasonalView() {
  const res = await fetch("/seasonal-voyages.json");
  if (!res.ok) throw Error("Missing seasonal data");
  const { panels, targets }: { panels: Record<string, Panel>; targets: string[] } = await res.json();
  if (targets.length !== 12 || panels.share?.results.length !== 8 || panels.departures?.results.length !== 8)
    throw Error("Incomplete comparison");
  return (metric: string) => {
    const p = panels[metric]!;
    const original = p.results.filter((r) => r.model === "original");
    const trend = p.results.filter((r) => r.model === "trend");
    const ref = original[0]!;
    const share = metric === "share";
    byId("ship-title").textContent = share
      ? "One extra hit. Luck could explain it."
      : "The calendar won every comparison.";
    const header = el(
      "div",
      { class: "season-header" },
      el("strong", {}, "Correct calls / 12"),
      el("span", {}, "Aug–Oct · 2021–24"),
    );
    const grid = el(
      "table",
      { class: "season-grid", "aria-label": "Monthly direction versus the prior-year calendar" },
      el(
        "thead",
        {},
        el(
          "tr",
          {},
          ...["Ice lead", "Original", "Ice trend"].map((label) => el("th", { scope: "col" }, label)),
        ),
      ),
    );
    const body = el("tbody");
    const baseline = track(p, targets);
    baseline.setAttribute("colspan", "2");
    baseline.querySelector("span")!.textContent = "seasonal baseline";
    body.append(el("tr", { class: "base-row" }, el("th", { scope: "row" }, "Calendar"), baseline));
    for (const lead of [1, 3, 7, 14]) {
      body.append(
        el(
          "tr",
          {},
          el("th", { scope: "row" }, lead === 1 ? "1 day" : lead + " days"),
          ...[original, trend].map((rows) =>
            track(
              rows.find((r) => r.lead === lead)!,
              targets,
              p.hits,
            ),
          ),
        ),
      );
    }
    grid.append(body);
    const key = el(
      "div",
      { class: "key-ships" },
      el("span", {}, "Correct"),
      el("span", {}, "Missed"),
      "± vs calendar",
    );
    const dots = el(
      "div",
      { class: "chance-dots", "aria-hidden": "true" },
      ...Array.from({ length: 120 }, (_, i) => el("i", { class: i < ref.asGood ? "lit" : "" })),
    );
    const luck = el(
      "div",
      { class: "luck" },
      dots,
      el(
        "div",
        {},
        el("strong", {}, ref.asGood + " / 120 shuffles"),
        el("small", {}, "matched or beat the original model."),
      ),
    );
    byId("season-panel").replaceChildren(
      header,
      grid,
      key,
      luck,
      el(
        "p",
        { class: "fine" },
        share
          ? "Asia share measures destinations. Rerouting is unknown."
          : "Every year · August down   September up   October up",
      ),
    );
    byId("season-details").querySelector("summary")!.textContent = share
      ? "What about the original 80%?"
      : "All 15 calls & methods";
    byId("context-score").replaceChildren(
      el("strong", {}, "Original " + ref.allHits + "/15  ·  Calendar " + p.heldOutHits + "/15"),
    );
    byId("season-audit").replaceChildren(
      table(
        "Paired results versus calendar",
        ["Days", "Model", "Wins", "Losses", "Shuffles ≥", "Adjusted p"],
        p.results.map((r) => [
          String(r.lead),
          r.model === "original" ? "Original" : "Ice trend",
          String(r.wins),
          String(r.losses),
          r.asGood + "/120",
          r.adjusted.toFixed(2),
        ]),
      ),
    );
  };
}
