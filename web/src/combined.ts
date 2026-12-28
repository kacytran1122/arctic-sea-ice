import { byId, el, table } from "./dom";
const labels = {
  sea_freight: "US sea freight",
  bulk_freight: "Bulk freight proxy",
  gas_europe: "European gas",
  gas_asia: "Asian LNG",
  gas_gap: "Asia / Europe gas",
  charters: "LNG charters",
  share: "Asia share",
  departures: "Departures",
};
const models = { original: "Original", trend: "Ice trend", both: "Both" };
type Result = {
  market: keyof typeof labels;
  model: keyof typeof models;
  lead: number;
  start: number;
  end: number;
  calendar: number;
  n: number;
  hits: number;
  passes: boolean;
  adjusted: number;
  halves: number[];
};
const percent = (n: number, d: number) => Math.round((100 * n) / d) + "%";
export async function showCombined() {
  const response = await fetch("/combined.json");
  if (!response.ok) throw Error("Missing study");
  const data: Result[] = await response.json();
  if (data.length !== 96) throw Error("Incomplete");
  const controls = document.querySelectorAll<HTMLButtonElement>("#blend-leads button");
  const toggle = byId<HTMLInputElement>("percent");
  let lead = 1;
  function draw() {
    controls.forEach((b) => b.setAttribute("aria-pressed", String(+b.value === lead)));
    const pct = toggle.checked;
    const grid = el(
      "table",
      { class: "matrix" },
      el("caption", {}, pct ? "Accuracy · calendar plus ice" : "Extra correct calls vs calendar"),
    );
    for (const [group, keys] of [
      ["Freight & gas", Object.keys(labels).slice(0, 6)],
      ["Yamal LNG", ["share", "departures"]],
    ] as const) {
      const body = el("tbody");
      body.append(
        el(
          "tr",
          {},
          ...[group, "Calendar", "+ Original", "+ Trend", "+ Both"].map((t) => el("th", { scope: "col" }, t)),
        ),
      );
      for (const key of keys) {
        const rows = data.filter((r) => r.market === key && r.lead === lead);
        const first = rows[0]!;
        const cells = Object.keys(models).map((m) => {
          const r = rows.find((row) => row.model === m)!;
          const gain = r.hits - r.calendar;
          const text = pct ? percent(r.hits, r.n) : gain === 0 ? "0" : gain > 0 ? "+" + gain : String(gain);
          return el(
            "td",
            {
              class: gain > 0 ? "better" : gain < 0 ? "worse" : "same",
              title: r.hits + " of " + r.n + " correct",
            },
            text,
          );
        });
        body.append(
          el(
            "tr",
            {},
            el("th", { scope: "row" }, labels[first.market], el("small", {}, first.start + "–" + first.end)),
            el("td", {}, pct ? percent(first.calendar, first.n) : first.calendar + "/" + first.n),
            ...cells,
          ),
        );
      }
      grid.append(body);
    }
    byId("blend-grid").replaceChildren(
      grid,
      el(
        "div",
        { class: "blend-key" },
        el("span", {}, "More"),
        el("span", {}, "Same"),
        el("span", {}, "Fewer"),
        "vs calendar",
      ),
    );
  }
  controls.forEach(
    (b) =>
      (b.onclick = () => {
        lead = +b.value;
        draw();
      }),
  );
  toggle.onchange = draw;
  draw();
  const prices = data.filter((r) => !["departures", "share"].includes(r.market));
  const passed = prices.filter((r) => r.passes).length;
  byId("blend-status").replaceChildren(
    el("strong", {}, passed ? "Possible signal" : "No reliable price signal"),
    el("span", {}, passed + " / " + prices.length + " price tests passed"),
  );
  byId("blend-audit").replaceChildren(
    table(
      "All combined forecasts",
      ["Series", "Days", "Added ice", "Calendar", "Blend", "Early Δ", "Late Δ", "Adjusted p"],
      data.map((r) => [
        labels[r.market],
        String(r.lead),
        models[r.model],
        r.calendar + "/" + r.n,
        r.hits + "/" + r.n,
        ...r.halves.map(String),
        r.adjusted.toFixed(3),
      ]),
    ),
  );
  byId("blend-body").hidden = false;
}
