import "./decade.css";
type Year = { year: number; hits: number[] };
type Test = {
  n: number;
  hits: number[];
  changed: number;
  wins: number;
  p: number;
  adjusted: number;
  yearly: Year[];
};
export type Decade = { results: Test[]; outside: { n: number; hits: number[] } };
const labels = ["EU + LNG¹", "EU pipelines", "UK pipelines"];
const score = (r: Test, i: number) => ((100 * r.hits[i]!) / r.n).toFixed(1) + "%";
export function decade(d: Decade) {
  const [short, eu, uk] = d.results as [Test, Test, Test];
  return `<div id="decade">
<div class="labrow"><div class="caption">European gas · Aug–Oct</div><small>One extra hit in 12 · No reliable gain</small></div>
<div class="decade-pair"><small>Inputs</small><small>Without ice</small><small>With ice</small><small>Net hits</small></div>
${d.results
  .map((r, i) => {
    const diff = r.hits[2]! - r.hits[1]!;
    return `<div class="decade-pair"><div>${labels[i]}<small>${r.yearly.length} summers</small></div>${[1, 2].map((j) => `<div class="decade-meter"><b>${score(r, j)}</b><small>${r.hits[j]}/${r.n}</small><div><i style="width:${score(r, j)}"></i></div></div>`).join("")}<strong class="${diff < 0 ? "loss" : ""}">${diff > 0 ? "+" : ""}${diff}</strong></div>`;
  })
  .join("")}
<small>¹ Yamal destinations only. No confirmed diversion history.</small>
<div class="yearcheck"><div class="labrow"><label for="study">Hits gained with ice</label><select id="study">${d.results.map((r, i) => `<option value="${i}" ${i === 1 ? "selected" : ""}>${labels[i]} · ${r.yearly[0]!.year}–${String(r.yearly.at(-1)!.year).slice(2)}</option>`).join("")}</select></div>
<div id="yearstrip"></div><small id="yearread" aria-live="polite"></small></div>
</div>
<details><summary>Was 83.3% luck? &nbsp; Paired test · p = ${short.p.toFixed(2)}</summary>
<p>Only one call changed in the original four summers. Swapping the two forecasts by whole summer gave at least that gain half the time. The result is consistent with chance.</p>
<p>All rows include seasonality and use the same European price target. The longer tests exclude LNG destinations. They cannot validate the original model directly. Outside 2021–24, ice took EU pipeline accuracy from ${d.outside.hits[1]}/${d.outside.n} to ${d.outside.hits[2]}/${d.outside.n}.</p>
<p>One-sided p · Original ${short.p.toFixed(2)} · EU ${eu.p.toFixed(2)} · UK ${uk.p.toFixed(2)}. All three equal 1.00 after Holm correction. Previously studied prices, revised observations and modern weights make this exploratory.</p>
<p><a href="https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gasm/default/table?lang=en">Eurostat</a> · Six suppliers, total gas less LNG. Missing data in 2019–20. <a href="https://www.gov.uk/government/statistics/gas-section-4-energy-trends">UK DESNZ 4.3</a> · Reported UK pipeline imports only. Yamal first shipped in December 2017.</p><a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/decade.md">Locked rules &amp; sources ↗</a></details>`;
}
export function bindDecade(root: HTMLElement, d: Decade) {
  const menu = root.querySelector<HTMLSelectElement>("#study")!,
    strip = root.querySelector<HTMLElement>("#yearstrip")!,
    info = root.querySelector<HTMLElement>("#yearread")!;
  function draw() {
    const r = d.results[Number(menu.value)]!;
    strip.replaceChildren();
    for (let year = r.yearly[0]!.year; year <= r.yearly.at(-1)!.year; year++) {
      const y = r.yearly.find((item) => item.year === year);
      const button = document.createElement("button");
      const diff = y ? y.hits[2]! - y.hits[1]! : 0;
      const detail = y
        ? `${year} · Without ice ${y.hits[1]}/3 · With ice ${y.hits[2]}/3`
        : `${year} · Missing EU imports`;
      button.type = "button";
      button.setAttribute("aria-label", detail);
      button.title = detail;
      button.className = !y ? "gap" : diff > 0 ? "better" : diff < 0 ? "worse" : "same";
      button.innerHTML = `<span>${!y ? "—" : diff > 0 ? "+" + diff : diff}</span><small>${String(year).slice(2)}</small>`;
      button.onfocus = button.onclick = () => {
        info.textContent = detail;
      };
      strip.append(button);
    }
    info.textContent = `${r.wins} corrected · ${r.changed - r.wins} lost · ${r.n - r.changed} unchanged${menu.value === "1" ? " · — missing" : ""}`;
  }
  menu.onchange = draw;
  draw();
}
