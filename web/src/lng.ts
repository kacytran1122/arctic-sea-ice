import { byId, el, table } from "./dom";
type Score = { market: string; lead: number; baseline: number; original: number[]; trend: number[] };
const total = (a: number[]) => a.reduce((x, y) => x + y, 0);
const labels = ["Global · steam turbine", "Yamal LNG voyages", "Diversion proxy"];
function mark(n: number) {
  const mark = el("span", { class: "ticks", "aria-hidden": "true" });
  for (let i = 0; i < 6; i++) mark.append(el("i", { class: i < n ? "on" : "" }));
  return el("div", {}, el("b", {}, String(n)), mark);
}
export async function showLNG() {
  const response = await fetch("/lng.json");
  if (!response.ok) throw Error("Missing study");
  const { results }: { results: Score[] } = await response.json();
  if (results.length !== 12) throw Error("Incomplete series");
  const wins = results
    .flatMap((r) => [total(r.original), total(r.trend)].map((n) => n > r.baseline))
    .filter(Boolean).length;
  const controls = document.querySelectorAll<HTMLButtonElement>("#lng-leads button");
  function draw(lead: number) {
    controls.forEach((b) => b.setAttribute("aria-pressed", String(+b.value === lead)));
    const rows = results.filter((r) => r.lead === lead);
    const heading = el(
      "div",
      { class: "scoreline key" },
      ...[lead + "-day ice", "Baseline", "Original", "Ice trend"].map((t) => el("span", {}, t)),
    );
    byId("lng-grid").replaceChildren(
      heading,
      ...rows.map((r, i) =>
        el(
          "div",
          { class: "scoreline" },
          el("div", {}, r.market, el("small", {}, labels[i]!)),
          mark(r.baseline),
          mark(total(r.original)),
          mark(total(r.trend)),
        ),
      ),
    );
  }
  controls.forEach((b) => (b.onclick = () => draw(+b.value)));
  draw(1);
  byId("lng-audit").replaceChildren(
    table(
      "Hits per summer out of three",
      ["Measure", "Ice", "Model", "2024 / 3", "2025 / 3"],
      results.flatMap((r) =>
        [
          ["Original", ...r.original.map(String)],
          ["Ice trend", ...r.trend.map(String)],
        ].map((scores) => [r.market, r.lead + "d", ...scores]),
      ),
    ),
  );
  byId("lng-title").textContent = wins
    ? wins + " comparisons beat baseline"
    : "Neither ice model beat the baseline";
  byId("lng-body").hidden = false;
}
