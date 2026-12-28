import { byId, el, table } from "./dom";

const markets = {
  sea_freight: "US deep-sea freight",
  bulk_freight: "Bulk freight proxy",
  gas_europe: "European gas",
  gas_asia: "Asian LNG",
  gas_gap: "Asia / Europe gas ratio",
};
type Result = {
  market: keyof typeof markets;
  start: number;
  model: "original" | "trend";
  lead: number;
  n: number;
  hits: number;
  calendar: number;
  p: number;
  adjusted: number;
  halves: number[];
  passes: boolean;
};
const models = { original: "Original", trend: "Ice trend" };
const pct = (hits: number, n: number) => ((100 * hits) / n).toFixed(1) + "%";
const signed = (v: number) => (v > 0 ? "+" : "") + v;

export function signalRows(results: Result[], lead: number) {
  return (Object.keys(markets) as (keyof typeof markets)[]).map((key) => {
    const pick = (model: Result["model"]) =>
      results.find((r) => r.market === key && r.model === model && r.lead === lead)!;
    const a = pick("original"),
      b = pick("trend");
    if (a.calendar !== b.calendar || a.n !== b.n) throw Error("Unequal samples");
    return { label: markets[key], a, b };
  });
}

function rate(hits: number, n: number, base?: number) {
  const fill = el("i");
  fill.style.width = pct(hits, n);
  return el(
    "div",
    { class: "hit-rate" },
    el("b", {}, pct(hits, n)),
    el("span", { class: "signal-track", "aria-hidden": "true" }, fill),
    el("small", {}, hits + " / " + n + (base === undefined ? "" : " (" + signed(hits - base) + ")")),
  );
}

export async function showSignals() {
  const response = await fetch("/monthly-signal.json");
  if (!response.ok) throw Error("Missing market replay");
  const { results }: { results: Result[] } = await response.json();
  const passed = results.filter((r) => r.passes).length;
  byId("signals-count").textContent = passed + " of " + results.length + " tests passed";
  byId("signals-head").textContent = passed ? "Possible links need live testing" : "No reliable price signal";
  byId("market-note").textContent = passed
    ? "Some historical links need further testing."
    : "Neither ice model reliably predicted whether freight or gas prices would rise next month.";
  const buttons = document.querySelectorAll<HTMLButtonElement>("#price-leads button");
  function draw(lead: number) {
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(Number(b.value) === lead)));
    const rows = signalRows(results, lead);
    const counts = rows.map(({ label, a, b }) =>
      el(
        "div",
        { class: "signal-row" },
        el(
          "div",
          { class: "market-label" },
          el("b", {}, label),
          el("small", {}, a.start + "–2025 · " + a.n + " months"),
        ),
        rate(a.calendar, a.n),
        rate(a.hits, a.n, a.calendar),
        rate(b.hits, b.n, b.calendar),
      ),
    );
    byId("signal-rows").replaceChildren(...counts);
    byId("signal-caption").textContent =
      "Using the " + lead + "-day ice forecast to call next month’s direction";
  }
  buttons.forEach((b) => (b.onclick = () => draw(Number(b.value))));
  draw(1);
  byId("signal-audit").replaceChildren(
    table(
      "All monthly comparisons",
      [
        "Market",
        "Ice lead",
        "Model",
        "Correct",
        "Calendar",
        "Gap (pp)",
        "First half¹",
        "Second half¹",
        "Raw p",
        "Adjusted p",
        "Passed",
      ],
      results.map((r) => [
        markets[r.market],
        r.lead + "d",
        models[r.model],
        r.hits + "/" + r.n,
        String(r.calendar),
        ((100 * (r.hits - r.calendar)) / r.n).toFixed(1),
        ...r.halves.map(signed),
        r.p.toFixed(4),
        r.adjusted.toFixed(4),
        r.passes ? "Yes" : "No",
      ]),
    ),
  );
}
