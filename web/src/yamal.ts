import { byId, el, table } from "./dom";

const labels = {
  DLNG: ["Dynagas LNG Partners", "DLNG · USD"],
  "9104.T": ["Mitsui O.S.K. Lines", "9104.T · JPY"],
  "TTE.PA": ["TotalEnergies", "TTE.PA · EUR"],
  unit: ["Russian LNG import value", "EU · €/tonne"],
  tonnes: ["Russian LNG imports", "EU · tonnes"],
  calls: ["Sabetta tanker visits", "Calls per day"],
} as const;
type Result = {
  market: keyof typeof labels;
  model: "original" | "trend";
  lead: number;
  n: number;
  hits: number;
  up: number;
  early: number;
  late: number;
  p: number;
  adjusted: number;
  passes: boolean;
};
const baseline = (r: Result) => Math.max(r.up, r.n - r.up);
const rate = (n: number) => Math.round((100 * n) / 21) + "%";
function cell(n: number, detail: string) {
  return el("div", {}, el("b", {}, String(n)), el("small", {}, detail));
}
export async function showYamal() {
  const response = await fetch("/yamal.json");
  if (!response.ok) throw Error("Missing Arctic results");
  const { results }: { results: Result[] } = await response.json();
  const available = results.filter((r) => r.n);
  const beat = available.filter((r) => r.hits > baseline(r)).length;
  const passed = available.filter((r) => r.passes).length;
  byId("yamal-count").textContent = passed + " of " + available.length + " tests passed";
  byId("market-note").textContent = passed
    ? "Some Arctic market links need live testing."
    : "Neither model reliably predicted the next month’s direction for Yamal-linked shares or Russian LNG imports.";
  byId("yamal-verdict").textContent = passed
    ? "The historical links need live testing before investors can rely on them."
    : beat
      ? "No reliable signal emerged across seven summers. Small effects could easily go undetected."
      : "Neither model beat the simple baseline in any completed test. Seven summers may miss small effects.";
  const buttons = document.querySelectorAll<HTMLButtonElement>("#yamal-leads button");
  function draw(lead: number) {
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(Number(b.value) === lead)));
    byId("yamal-caption").textContent =
      "The " + lead + "-day forecast is for ice. Every market call covers the following month.";
    const rows = results.filter((r) => r.lead === lead);
    const grid = byId("yamal-rows");
    grid.replaceChildren();
    for (const a of rows.filter((r) => r.model === "original")) {
      if (a.market === "DLNG" || a.market === "unit") {
        grid.append(
          el(
            "div",
            { class: "y-key" },
            ...[
              a.market === "DLNG" ? "Share prices" : "Trade & activity",
              "Baseline",
              "Original",
              "Ice trend",
            ].map((x) => el("span", {}, x)),
          ),
        );
      }
      const b = rows.find((r) => r.model === "trend" && r.market === a.market)!;
      const [name, unit] = labels[a.market];
      const label = el("div", {}, name, el("small", {}, unit));
      const scores = a.n
        ? [
            cell(baseline(a), a.up >= 11 ? "Always up" : "Flat/down"),
            cell(a.hits, rate(a.hits)),
            cell(b.hits, rate(b.hits)),
          ]
        : [el("span", { class: "missing" }, "PortWatch data unavailable · 8 tests unscored")];
      grid.append(el("div", { class: "y-result" }, label, ...scores));
    }
  }
  buttons.forEach((b) => b.addEventListener("click", () => draw(Number(b.value))));
  draw(1);
  byId("yamal-audit").replaceChildren(
    table(
      "Monthly calls by market, model and ice lead",
      ["Market", "Ice", "Model", "Hits", "Up", "Flat/down", "2019–21", "2022–25", "Raw p", "Holm p", "Pass"],
      results.map((r) => [
        labels[r.market][0],
        r.lead + "d",
        r.model === "trend" ? "Ice trend" : "Original",
        ...(r.n
          ? [
              r.hits + "/21",
              String(r.up),
              String(21 - r.up),
              r.early + "/9",
              r.late + "/12",
              r.p.toFixed(4),
              r.adjusted.toFixed(4),
              r.passes ? "Yes" : "No",
            ]
          : ["N/A", "–", "–", "–", "–", "–", "1", "–"]),
      ]),
    ),
  );
}
