type Month = {
  month: string;
  calls: boolean[];
  up: boolean;
  gas: number;
  flows: number[];
  shares: number[];
  ice: number;
  asiaUp: boolean;
};
export type Observed = {
  rows: Month[];
  correct: number[];
  wins: number;
  losses: number;
  mechanism: number;
  days: number;
  arrivals: number;
};
const labels = ["Calendar", "Calendar + ice", "Flows + LNG", "Flows + LNG + ice"];
const months = ["Aug", "Sep", "Oct"];
const stamp = (r: Month) => months[Number(r.month.slice(5)) - 8] + " " + r.month.slice(0, 4);
const right = (r: Month, i: number) => (i === 0 ? r.calls[3] === r.up : r.ice > 0 === r.asiaUp);
export function observed(d: Observed) {
  const n = d.rows.length;
  const changed = d.rows.filter((r) => r.calls[1] !== r.calls[3]).length;
  return `<div class="labgrid replay-eu" id="observed">
<div><div class="caption">EU gas · Observed flows · Aug–Oct 2021–24</div>
${d.correct.map((v, i) => `<div class="result-line"><span>${labels[i]}</span><div><i style="width:${(v / n) * 100}%"></i></div><strong>${((100 * v) / n).toFixed(1)}%</strong><small>${v}/${n}</small></div>`).join("")}
<small>All include seasonality. Flows &amp; LNG changed <strong>${changed} calls</strong>.</small></div>
<div><div class="caption">Ice to Asia to gas · Weak evidence</div>
<div class="checks"><small></small>${[2021, 2022, 2023, 2024].map((y) => `<small>${y}</small>`).join("")}</div>
${["Gas price", "Asia share"].map((label, i) => `<div class="checks"><small>${label}</small>${d.rows.map((r, j) => `<button type="button" data-pick="${j}" aria-label="${stamp(r)} · ${label} · ${right(r, i) ? "correct" : "miss"}" class="${right(r, i) ? "hit" : "wrong"}">${right(r, i) ? "✓" : "×"}</button>`).join("")}<small>${i === 0 ? d.correct[3] : d.mechanism}/${n}</small></div>`).join("")}
<small>Asia share tracks destinations, not confirmed diversions.</small>
<div id="observed-read" aria-live="polite"></div></div></div>
<details><summary>${d.days} days of pipeline flows · ${d.arrivals} LNG arrivals · Methods</summary>
<p>Each year runs August to October. Select a square to inspect a month. Gas uses the combined forecast. Asia tests whether easier ice predicts a rising Asian share of Yamal departures. Ice corrected ${d.wins} gas call and lost ${d.losses} against flows and LNG alone. Four summers leave considerable uncertainty.</p>
<p>We compare two complete months of <a href="https://www.bruegel.org/dataset/european-natural-gas-imports">Bruegel / ENTSOG pipeline imports</a> and the Asian share of Yamal arrivals from <a href="https://doi.org/10.5281/zenodo.19571058">Zhou’s LNG-T3</a> (CC BY 4.0). We leave one month before the <a href="https://fred.stlouisfed.org/series/PNGASEUUSDM">IMF price</a> target. These reconstructed data omit original bookings. No simulated capacity enters this replay.</p>
<a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/observed-flows.md">Locked rules</a> · <a href="/observed.json">Data</a></details>`;
}
export function bindObserved(root: HTMLElement, d: Observed) {
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-pick]");
  function pick(i: number) {
    const r = d.rows[i]!;
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.pick) === i)));
    const older = ["May", "Jun", "Jul"][i % 3],
      recent = ["Jun", "Jul", "Aug"][i % 3];
    root.querySelector("#observed-read")!.innerHTML =
      `<small><strong>${stamp(r)}</strong> · Gas ${r.up ? "up" : "down"} $${Math.abs(r.gas).toFixed(2)}/MMBtu · Asia share ${r.asiaUp ? "up" : "flat / down"}</small><br><small>${older} to ${recent} · ${r.flows.map((v) => v.toFixed(0)).join(" to ")} million m³/day · ${r.shares.map((v) => (100 * v).toFixed(0) + "%").join(" to ")} Asia</small>`;
  }
  buttons.forEach((b) => {
    b.onclick = b.onfocus = () => pick(Number(b.dataset.pick));
  });
  pick(0);
}
