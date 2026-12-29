import result from "../data/dated-ttf.json";
import "./dated.css";

const name = (d: string) =>
  new Date(d + "-01T00:00Z").toLocaleDateString("en-GB", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const date = (d: string) =>
  new Date(d + "T00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const label = (r: (typeof result.rows)[number]) =>
  r.gap ? "Gap" : r.base === r.ice ? "Same" : r.ice === r.actual ? "Helped" : "Hurt";
const dir = (up: boolean) => (up ? "Up" : "Flat or down");
const pct = (n: number) => ((100 * n) / result.n).toFixed(1) + "%";

export function showDated(root: HTMLElement) {
  root.innerHTML = `<p class="dt-answer">Adding ice corrected ${result.wins} call and turned ${result.losses} correct calls into misses.</p>
 <div class="dt-scores">${(["base", "ice"] as const).map((key, i) => `<div><span>${i ? "With Arctic ice" : "Without ice"}</span><strong>${pct(result[key])}</strong><span>${result[key]} / ${result.n} correct</span><div><i style="width:${pct(result[key])}"></i></div></div>`).join("")}</div>
 <div class="dt-tools"><h3>What changed?</h3><span>2015–2025 · TTF direction</span></div>
 <div class="dt-layout">
 <div>
 <div class="dt-grid"><span></span>${"JFMAMJJASOND"
   .split("")
   .map((m) => `<span>${m}</span>`)
   .join("")}
 ${result.rows.map((r, i) => `${i % 12 === 0 ? `<b>${r.target.slice(0, 4)}</b>` : ""}<button type="button" class="dt-${label(r)}" aria-label="${name(r.target)} · ${label(r)}"></button>`).join("")}</div>
 <div class="dt-key">${["Helped", "Hurt", "Same", "Gap"].map((s, i) => `<span><i class="dt-${s}"></i>${s} ${[result.wins, result.losses, result.n - result.wins - result.losses, result.rows.length - result.n][i]}</span>`).join("")}</div>
 </div>
 <div class="dt-receipt" aria-live="polite"></div>
 </div>
 <details><summary>Test rules &amp; missing months</summary>
 <p>At each month-end we forecast whether next month’s Dutch TTF spot average would rise. Both Ridge models used the calendar and latest published TTF price. One added the year-over-year change in Arctic sea ice extent.</p>
 <p>Only training outcomes published by the cutoff counted. The test uses dated <a href="https://gme.mercatoelettrico.org/Home/Newsletter">GME</a> reports and <a href="https://nsidc.org/sea-ice-today/analyses">NSIDC</a> releases. They can contain later corrections. Arctic-wide ice measures a different signal from route opening.</p>
 <p>${result.n} of 132 months scored. Missing August gas prices leave August and September unscored. Select a gap for its reason. The paired year test gave p = ${result.p.toFixed(3)}.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/dated-ttf.md">Method</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/data/ttf-releases.json">Dated sources</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/web/data/dated-ttf.json">All forecasts</a></details>`;
  const buttons = root.querySelectorAll<HTMLButtonElement>(".dt-grid button");
  function inspect(i: number) {
    const r = result.rows[i]!;
    buttons.forEach((b, j) => {
      b.setAttribute("aria-pressed", String(i === j));
      b.tabIndex = i === j ? 0 : -1;
    });
    root.querySelector(".dt-receipt")!.innerHTML =
      `<div><strong>${name(r.target)}</strong><b>${label(r)}</b></div>
 ${
   r.gap
     ? `<p>${r.gap}. No paired score.</p>`
     : `
 <div>Without ice<b>${dir(r.base!)}</b></div><div>With ice<b>${dir(r.ice!)}</b></div><div>Actual<b>${dir(r.actual!)}</b></div>
 <div class="dt-cut">Cutoff<b>${date(r.cutoff)}</b></div>
 <div><a href="${r.priceSource}">TTF published</a><b>${date(r.priceDate!)}</b></div>
 <div><a href="${r.iceSource}">Ice published</a><b>${date(r.iceDate!)}</b></div>
 <div><a href="${r.outcomeSource}">Result published</a><b>${date(r.known!)}</b></div>`
 }`;
  }
  buttons.forEach((b, i) => {
    b.onclick = b.onfocus = () => inspect(i);
    b.onkeydown = (e) => {
      const jump: Record<string, number> = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 12, ArrowUp: -12 };
      if (jump[e.key]) {
        e.preventDefault();
        buttons[i + jump[e.key]!]?.focus();
      }
    };
  });
  inspect(result.rows.findLastIndex((r) => r.ice !== r.base));
}
