import "./summers.css";
type Call = {
  month: string;
  flows: number[];
  cargo: number[];
  prices: number[];
  up: boolean;
  calls: boolean[];
};
export type Summer = {
  rows: Call[];
  hits: number[];
  p: number;
  adjusted?: number;
  rises?: number;
  iceChanges?: number;
  changes: number;
  wins: number;
};
const months = ["May", "Jun", "Jul", "Aug", "Sep", "Oct"];
const labels = ["Seasonality", "+ Pipelines", "+ Yamal cargoes", "+ Arctic ice"];
const source = (year: number) =>
  year <= 2020
    ? "Oxford · NSR carriers"
    : year <= 2023
      ? "LNG-T3 · Asia departures"
      : year <= 2025
        ? "CHNL · Asia departures"
        : "Bellona · Eastbound cargoes";
const arrow = (v: boolean) => (v ? "up" : "down");
export function summers(complete: boolean) {
  return `<div id="summers"><div class="labrow"><label for="summer-coverage">Yamal LNG · Aug–Oct</label><select id="summer-coverage">${complete ? '<option value="2" selected>EU · Six suppliers · 9 summers</option>' : ""}<option value="0">Norway to Netherlands · 9 summers</option><option value="1">EU · Six suppliers · 7 summers</option></select></div>
<div class="labgrid"><div><div class="caption" id="summer-title"></div><div id="summer-bars"></div><small id="summer-note"></small></div>
<div><div id="summer-grid"></div><small id="rebuild-key"></small><div id="cargo-read" aria-live="polite"></div></div></div>
<details id="judgment"><summary>Investor review · No reliable edge</summary>
<p>Across nine EU summers the full model beat seasonality by two calls. In 2020 it got all three right while the calendar missed all three. Across the other eight summers it trailed by one. Calling every month higher beat both in this sample.</p>
<p>The full model and calendar disagreed eight times. The summer-level paired test gave p = 0.422. Direction alone ignores the size of moves, execution prices and costs. Test future calls against a tradable gas contract before using this for decisions.</p></details>
<details><summary>Sources &amp; luck test</summary>
<p>The first four rows add inputs in order. Always up is a separate reference. Each square scores the full forecast. Select a month to see the two earlier input months and the subsequent IMF European gas price change. down includes flat. Flow is daily average gas imports less LNG.</p>
<p>Counts change definition across sources. We compare changes within summers only. Early records track Northern Sea Route carriers. Later data track Asian destinations or eastbound shipments. These do not confirm diversions. The May 2026 zero is inferred.</p>
<p>2019–20 EU estimates sum 27 national Eurostat reports for six suppliers. Import volumes proxy pipeline flows. Independent national sums matched all 336 published supplier and product figures in the other summers within rounding. The nine-summer EU test swaps the full and seasonal calls by summer. Earlier panels used the pipeline baseline and Holm correction. Inputs may have been revised.</p>
<a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/eu-nine.md">EU reconstruction</a> · <a href="/eu-nine.json">Nine summers</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/yamal-summers.md">Sources &amp; locked rules</a> · <a href="/yamal-summers.json">Monthly data</a></details></div>`;
}
export function bindSummers(root: HTMLElement, tests: Summer[]) {
  const get = (s: string) => root.querySelector<HTMLElement>("#" + s)!;
  const select = get("summer-coverage") as HTMLSelectElement;
  function draw() {
    const d = tests[Number(select.value)]!,
      n = d.rows.length;
    const complete = d.rises !== undefined;
    get("judgment").hidden = !complete;
    get("rebuild-key").textContent = complete ? "* Rebuilt from national reports · 2019–20" : "";
    const diff = d.hits[3]! - d.hits[0]!;
    get("summer-title").textContent =
      diff === 0
        ? "Tied seasonality"
        : diff < 0
          ? `${-diff} fewer correct than seasonality`
          : `${diff} more correct than seasonality`;
    get("summer-bars").innerHTML = (complete ? [...d.hits, d.rises!] : d.hits)
      .map(
        (v, i) =>
          `<div class="sy-line"><span>${labels[i] ?? "Always up"}</span><div><i style="width:${(100 * v) / n}%"></i></div><b>${((100 * v) / n).toFixed(1)}%</b><small>${v}/${n}</small></div>`,
      )
      .join("");
    get("summer-note").textContent = complete
      ? `vs seasonality · ${d.wins} fixed · ${d.changes - d.wins} lost · p = ${d.p.toFixed(3)}`
      : `vs pipeline baseline · ${d.wins} fixed · ${d.changes - d.wins} lost · adjusted p = ${d.adjusted!.toFixed(3)}`;
    const grid = get("summer-grid");
    let html = "<span></span>";
    for (let y = 18; y <= 26; y++)
      html += "<small>" + y + (complete && (y === 19 || y === 20) ? "*" : "") + "</small>";
    for (let m = 8; m <= 10; m++) {
      html += "<small>" + months[m - 5] + "</small>";
      for (let y = 2018; y <= 2026; y++) {
        const t = y + "-" + String(m).padStart(2, "0"),
          r = d.rows.find((x) => x.month === t);
        const hit = r?.calls[3] === r?.up;
        html += r
          ? `<button type="button" data-summer="${t}" class="${hit ? "sy-hit" : "sy-miss"}" aria-label="${t} · ${hit ? "correct" : "miss"}">${hit ? "✓" : "×"}</button>`
          : '<span title="Missing pipeline data">—</span>';
      }
    }
    grid.innerHTML = html;
    const buttons = grid.querySelectorAll<HTMLButtonElement>("button");
    function show(r: Call) {
      buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.summer === r.month)));
      const y = Number(r.month.slice(0, 4)),
        i = Number(r.month.slice(5)) - 8;
      get("cargo-read").innerHTML =
        `<div class="labrow"><strong>${months[i + 3]} ${y} · Forecast ${arrow(r.calls[3]!)} Actual ${arrow(r.up)}</strong><small>$${r.prices.map((x) => x.toFixed(2)).join(" to ")} / MMBtu</small></div>
<small>${months[i]} to ${months[i + 1]} · ${r.cargo.join(" to ")} voyages · ${r.flows.map((x) => x.toFixed(1)).join(" to ")} million m³/day</small>
<small>${source(y)}</small>`;
    }
    buttons.forEach((b) => {
      b.onclick = b.onfocus = () => show(d.rows.find((r) => r.month === b.dataset.summer)!);
    });
    show(complete ? d.rows.find((r) => r.month === "2020-08")! : d.rows.at(-1)!);
  }
  select.onchange = draw;
  draw();
}
