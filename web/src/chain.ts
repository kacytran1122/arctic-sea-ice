import { lagStudy } from "./lags";
import { monthly } from "./monthly";
import years from "../data/yamal-chain.json";
import { viewHead } from "./viewHead";
import "./chain.css";

const links = [
  ["Less June ice", "Earlier opening"],
  ["Earlier opening", "More LNG to Asia"],
  ["More LNG to Asia", "Less to Europe"],
  ["Less to Europe", "Lower EU imports"],
  ["Lower EU imports", "Higher TTF"],
  ["Lower EU imports", "Lower JKM − TTF"],
];
const date = (day: number) =>
  new Date(Date.UTC(2001, 0, day)).toLocaleDateString("en-GB", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
const delta = (n: number) => (n < 0 ? "−" : "+") + Math.abs(n).toFixed(2);
const states = ["Matched", "Missed", "No trigger"];
const status = (v: boolean | null) => (v === null ? 2 : v ? 0 : 1);
function detail(row: (typeof years)[number]) {
  const volume = row.source === "Oxford";
  const pair = (title: string, values: number[], format = (n: number) => String(n)) =>
    `<div><span>${title}</span>${values.map((n) => `<b>${format(n)}</b>`).join("")}</div>`;
  return `<div class="ch-head"><span>${row.source}</span><b>${row.year - 1}</b><b>${row.year}</b></div>
 ${pair("June ice", row.ice, (n) => n.toFixed(1) + "%")}
 ${pair("First open day", row.opening, date)}
 <small>Yamal · ${volume ? "million tonnes" : "recorded voyages"}</small>
 ${pair("Asia", row.asia)}${pair("Europe", row.europe)}
 <small>Russian LNG · billion m³</small>
 ${pair("EU imports", row.imports, (n) => (n / 1000).toFixed(2))}
 <small>Annual change · €/MWh</small>
 <div><span>Dutch TTF</span><strong>${delta(row.ttf)}</strong></div>
 <div><span>JKM − TTF</span><strong>${delta(row.spread)}</strong></div>`;
}
export function showChain(root: HTMLElement) {
  const views = [
    ["1–3 months", "ym-lag", "lag-title", lagStudy],
    ["Same month", "ym-month", "monthly-title", monthly],
    ["Yearly", "ym-year", "chain-title", yearly],
  ] as const;
  root.innerHTML = `<div class="switch view-switch ym-switch" role="group" aria-label="Yamal study period">
  ${views.map(([name, id]) => `<button type="button" aria-controls="${id}">${name}</button>`).join("")}</div>
  ${views.map(([, id]) => `<div id="${id}" hidden></div>`).join("")}`;
  const controls = root.querySelectorAll<HTMLButtonElement>(".ym-switch button");
  const panels = views.map(([, id, , render]) => {
    const panel = root.querySelector<HTMLElement>("#" + id)!;
    render(panel);
    return panel;
  });
  function switchView(i: number) {
    root.setAttribute("aria-labelledby", views[i]![2]);
    controls.forEach((button, j) => {
      button.setAttribute("aria-pressed", String(i === j));
      panels[j]!.hidden = i !== j;
    });
  }
  controls.forEach((b, i) => (b.onclick = () => switchView(i)));
  switchView(0);
}

function yearly(root: HTMLElement) {
  root.innerHTML = `${viewHead({
   id: "chain-title",
   kicker: "Yamal LNG, 2019–2025",
   question: "When Asia got more, did Europe get less?",
   verdict: "Only in 2020.",
   note: `In 2021 and 2023, recorded voyages to both regions rose. ${years.filter((y) => y.hits.every(Boolean)).length} of ${years.length} years matched every step.`,
 })}
 <div class="ch-layout"><div>
 <div class="ch-grid">
 <div class="ch-labels"><small>Year vs prior</small>${links.map(([input, outcome]) => `<div><span>${input}</span><b>${outcome}</b></div>`).join("")}</div>
 ${years.map((row, i) => `<button type="button" data-compare="${i}" aria-label="${row.year} versus ${row.year - 1}. ${links.map((l, j) => l.join(", ") + ": " + states[status(row.hits[j]!)]).join(". ")}"><b>${String(row.year).slice(2)}</b>${row.hits.map((v) => `<span><i class="ch-s${status(v)}"></i></span>`).join("")}</button>`).join("")}
 <div class="ch-count"><small>Hits</small>${links.map((_, i) => `<b>${years.filter((y) => y.hits[i]).length}/${years.filter((y) => y.hits[i] !== null).length}</b>`).join("")}</div>
 </div>
 <div class="ch-key">${states.map((s, i) => `<span><i class="ch-s${i}"></i>${s}</span>`).join("")}</div>
 </div><aside aria-live="polite" aria-label="Year comparison"></aside></div>
 <p class="ch-note">Select a year. Each row compares it with the previous year. Only years meeting the first condition count.</p>
 <details><summary>Sources &amp; limits</summary>
 <p>TTF is the Dutch gas price. JKM tracks Asian LNG. June ice averages four Arctic seas. Opening means a continuous path below 15% ice. Ice-class ships can sail earlier.</p>
 <p>Each pair uses one source. <a href="https://www.oxfordenergy.org/wpcms/wp-content/uploads/2021/07/Is-Russian-LNG-a-Threat-to-Russias-Pipeline-Gas-in-Europe-NG-171.pdf#page=19">Oxford</a> reports tonnes. <a href="https://zenodo.org/records/19571058">Zhou’s LNG-T3</a> reconstructs voyages from incomplete vessel signals. <a href="https://chnl.no/news/lng-export-from-the-yamal-lng-project-in-2024/">CHNL 2024</a> and <a href="https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/">2025</a> exclude Kildin transfers here. The two surveys count different voyages in 2024.</p>
 <p><a href="https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gas/default/table?lang=en">Eurostat</a> covers all Russian LNG imported by the EU. We summed monthly data for 2025. Prices average twelve monthly <a href="https://aegis.acer.europa.eu/chest/dataitems/1220/view">ACER</a> observations. Annual totals include months before opening. These comparisons cannot establish diversions, causation or forecast accuracy.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/yamal-chain.md">Test rules</a> · <a href="#spread">Monthly price backtest</a></details>`;
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-compare]");
  function select(i: number) {
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    root.querySelector("aside")!.innerHTML = detail(years[i]!);
  }
  buttons.forEach((b, i) => (b.onclick = () => select(i)));
  select(3);
}
