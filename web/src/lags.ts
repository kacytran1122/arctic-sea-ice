import data from "../data/yamal-lags.json";
import { viewHead } from "./viewHead";
import "./lags.css";

type Group = keyof typeof data;
type Series = "imports" | "ttf";
function plot(group: Group, key: Series, adjusted: boolean) {
  const supply = key === "imports";
  const series = data[group];
  const bound = supply ? 225 : 45;
  const fmt = (v: number) => (v < 0 ? "−" : "+") + Math.abs(v).toFixed(supply ? 1 : 2);
  const pos = (v: number) => 50 + (50 * v) / bound;
  return `<div class="lag-plot ${key}"><h3>${supply ? "EU imports of Russian LNG" : "Dutch TTF gas price"}</h3>
 <div class="lag-unit">${supply ? "Million m³ of gas" : "€ per MWh"}</div>
 <div class="lag-axis" aria-hidden="true"><span>−${bound}</span><span>0</span><span>+${bound}</span></div>
 ${series
   .map((r) => {
     const v = r[key],
       low = adjusted ? v.low : v.lo,
       high = adjusted ? v.high : v.hi;
     return `<div class="lag-row"><div>${r.h} month${r.h === 1 ? "" : "s"} <span>· ${r.n} pairs</span><strong>${fmt(v.mid)}</strong></div>
 <div class="lag-track" aria-hidden="true"><i style="left:${pos(low)}%;width:${pos(high) - pos(low)}%"></i><b style="left:${pos(v.mid)}%"></b></div>
 <div class="lag-range">${fmt(low)} to ${fmt(high)}</div></div>`;
   })
   .join("")}</div>`;
}
export function lagStudy(root: HTMLElement) {
  root.innerHTML = `${viewHead({
   id: "lag-title",
   kicker: "Yamal LNG, 2020–2025",
   question: "Does Asia-bound LNG tighten EU supply?",
   verdict: `${data.voyages.filter((r) => r.supported).length} of 3 lags support it.`,
   note: "No clear evidence of lower imports and higher prices at any lag.",
 })}
 <div class="lag-tools"><div class="switch" role="group" aria-label="Shipment measure">
 <button type="button" aria-pressed="true">Voyages</button><button type="button" aria-pressed="false">Volume</button></div>
 <label><input type="checkbox" checked> Adjust for six tests</label></div>
 <div class="lag-results" aria-live="polite"></div>
 <details><summary>Method &amp; data</summary>
 <p>We compared each later month with the departure month, adjusting for calendar month, year and total recorded Yamal exports. Voyages use shipment counts. Volume uses estimated liquid LNG volumes.</p>
 <p>Dots show estimates. Lines show approximate 95% intervals grouped by departure year. The default widens them to account for six comparisons. A range spanning zero leaves the direction uncertain.</p>
 <p>Only five to six years of overlapping observations. EU imports cover Russian LNG from all terminals. These results cannot establish cargo diversions or causality.</p>
 <p><a href="https://zenodo.org/records/19571058">Zhou’s LNG-T3</a> · <a href="https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/">CHNL</a> · <a href="https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gasm/default/table?lang=en">Eurostat</a> · <a href="https://aegis.acer.europa.eu/chest/dataitems/1220/view">ACER</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/yamal-lags.md">Test rules</a></p></details>`;
  const controls = root.querySelectorAll("button");
  const adjust = root.querySelector("input")!;
  let group: Group = "voyages";
  function draw() {
    controls.forEach((b, i) => b.setAttribute("aria-pressed", String((i === 0) === (group === "voyages"))));
    root.querySelector(".lag-results")!.innerHTML =
      `<div class="lag-caption">${group === "voyages" ? "Per extra Asia-bound voyage" : "Per extra 100,000 m³ of LNG sent to Asia"}<span>${group === "voyages" ? "2020–25 departures" : "2020–24 departures"}</span></div>
 <div class="lag-pair">${plot(group, "imports", adjust.checked)}${plot(group, "ttf", adjust.checked)}</div>
 <div class="lag-key"><i></i>${adjust.checked ? "Adjusted " : ""}95% interval · All six ranges include zero</div>`;
  }
  controls.forEach(
    (b, i) =>
      (b.onclick = () => {
        group = i ? "volume" : "voyages";
        draw();
      }),
  );
  adjust.onchange = draw;
  draw();
}
