import original from "../data/dated-ttf.json";
import expanded from "../data/extended-ttf.json";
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
const label = (r: (typeof original.rows)[number]) =>
  r.gap ? "Gap" : r.base === r.ice ? "Same" : r.ice === r.actual ? "Helped" : "Hurt";
const dir = (up: boolean) => (up ? "Up" : "Flat or down");
const summer = expanded.rows.filter((r) => r.septemberPct);
const summerHits = summer.filter((r) => r.base === r.actual).length;
export function showDated(root: HTMLElement, full = true) {
  const result = full ? expanded : original;
  const pct = (n: number) => ((100 * n) / result.n).toFixed(1) + "%";
  const file = full ? "extended" : "dated";
  const repo = "https://github.com/kacytran1122/arctic-sea-ice/blob/main";
  root.innerHTML = `<div class="dt-switch"><p class="dt-answer">With ice, ${result.base - result.ice} fewer correct forecasts.</p>
 <div role="group" aria-label="Replay"><button aria-pressed="${full}">Expanded · ${expanded.n}</button><button aria-pressed="${!full}">Original · ${original.n}</button></div></div>
 <div class="dt-scores">${(["base", "ice"] as const).map((key, i) => `<div><span>${i ? "With Arctic ice" : "Without ice"}</span><strong>${pct(result[key])}</strong><span>${result[key]} / ${result.n} correct</span><div><i style="width:${pct(result[key])}"></i></div></div>`).join("")}</div>
 <div class="dt-tools"><h3>Monthly calls</h3><span>${full ? `Aug &amp; Sep · ${summerHits}/${summer.length} correct with or without ice` : "2015–2025 · TTF direction"}</span></div>
 <div class="dt-layout">
 <div>
 <div class="dt-grid"><span></span>${"JFMAMJJASOND"
   .split("")
   .map((m) => `<span>${m}</span>`)
   .join("")}
 ${result.rows.map((r, i) => `${i % 12 === 0 ? `<b>${r.target.slice(0, 4)}</b>` : ""}<button type="button" class="dt-${label(r)} ${full && original.rows[i]?.gap && !r.gap ? "dt-new" : ""}" aria-label="${name(r.target)} · ${label(r)}${full && original.rows[i]?.gap && !r.gap ? " · recovered" : ""}"></button>`).join("")}</div>
 <div class="dt-key">${["Helped", "Hurt", "Same", "Gap"].map((s, i) => `<span><i class="dt-${s}"></i>${s} ${[result.wins, result.losses, result.n - result.wins - result.losses, result.rows.length - result.n][i]}</span>`).join("")}</div>
 </div>
 <div class="dt-receipt" aria-live="polite"></div>
 </div>
 <details><summary>${full ? "● 25 recovered · 1 missing" : "26 missing"} &nbsp; / &nbsp; Test rules</summary>
 <p>At each month-end, predict whether next month’s average Dutch TTF spot price will rise. Both models use the calendar and latest published price. One adds the annual change in Arctic ice extent.</p>
 <p>${full ? "Dots mark recovered months. October GME reports establish September’s direction and let us infer August’s direction even after rounding. We never enter an August price. Two dated NSIDC summaries and one reported tie restore three ice comparisons. June 2016 lacks April ice data after a satellite outage." : "The original test requires two published price levels. Missing August prices block 22 comparisons. Four months lack ice reports."}</p>
 <p>Each fit uses only information released by its cutoff. Archives can contain later corrections. The paired year test finds no evidence of improvement (p = ${result.p.toFixed(3)}).</p>
 <a href="${repo}/docs/${full ? "ttf-gap-audit" : "dated-ttf"}.md">Method</a> · <a href="${repo}/data/ttf-releases.json">Sources</a>${full ? ` · <a href="${repo}/data/ttf-supplement.json">Supplement</a>` : ""} · <a href="${repo}/web/data/${file}-ttf.json">Forecasts</a></details>`;
  root.querySelectorAll<HTMLButtonElement>(".dt-switch button").forEach((button, i) => {
    button.onclick = () => {
      showDated(root, i === 0);
      root
        .querySelector<HTMLButtonElement>('.dt-switch [aria-pressed="true"]')
        ?.focus({ preventScroll: true });
    };
  });
  const buttons = root.querySelectorAll<HTMLButtonElement>(".dt-grid button");
  function inspect(i: number) {
    const r = result.rows[i]!;
    const recovered = full && original.rows[i]?.gap && !r.gap;
    const note = recovered
      ? r.target.endsWith("-08")
        ? "Inferred direction · October GME"
        : r.target.endsWith("-09")
          ? "Reported change · October GME"
          : r.target === "2017-06"
            ? "NSIDC tie counted as zero change"
            : "NSIDC mean · Rick Thoman"
      : "";
    buttons.forEach((b, j) => {
      b.setAttribute("aria-pressed", String(i === j));
      b.tabIndex = i === j ? 0 : -1;
    });
    root.querySelector(".dt-receipt")!.innerHTML =
      `<div><strong>${name(r.target)}</strong><b>${label(r)}</b></div>
 ${
   r.gap
     ? `<p>${r.gap}. ${r.target === "2016-06" ? "April satellite outage." : "No paired score."}</p>`
     : `
 <div>Without ice<b>${dir(r.base!)}</b></div><div>With ice<b>${dir(r.ice!)}</b></div><div>Actual<b>${dir(r.actual!)}</b></div>
 <div class="dt-cut">Cutoff<b>${date(r.cutoff)}</b></div>
 <div><a href="${r.priceSource}">TTF published</a><b>${date(r.priceDate!)}</b></div>
 <div><a href="${r.iceSource}">Ice published</a><b>${date(r.iceDate!)}</b></div>
 <div><a href="${r.outcomeSource}">Outcome known</a><b>${date(r.known!)}</b></div>${note ? `<small>${note}</small>` : ""}`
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
  inspect(result.rows.findLastIndex((r) => (full ? r.target.endsWith("-08") : r.ice !== r.base)));
}
