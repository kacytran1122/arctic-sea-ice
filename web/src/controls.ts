import report from "../data/gas-controls.json";
import lags from "../data/yamal-lags.json";
import "./controls.css";

const f = report.forecast;
const count = (key: "base" | "ice") => f.calls.filter((c) => c[key] === c.up).length;
const money = (n: number) => "€" + n.toFixed(2);
function chart(key: "ttf" | "imports") {
  const price = key === "ttf";
  const prior = lags.voyages[0]![key];
  const bound = price ? 11 : 320;
  const fmt = (n: number) => (n < 0 ? "−" : "+") + Math.abs(n).toFixed(price ? 2 : 1);
  const pos = (n: number) => 50 + (50 * n) / bound;
  const panels = [[prior.mid, prior.low, prior.high], report.full[key], report.outside[key]];
  return `<div class="gc-chart"><h4>${price ? "Dutch TTF" : "EU Russian LNG imports"}</h4><span>${price ? "€/MWh" : "Million m³ of gas"}</span>
 ${panels
   .map((values, i) => {
     const [mid, low, high] = values as [number, number, number];
     return `<div class="gc-row"><div>${["Original", "Adjusted", "Excluding 2022"][i]}<b>${fmt(mid)}</b></div>
 <div class="gc-track" aria-hidden="true"><i style="left:${pos(low)}%;width:${pos(high) - pos(low)}%"></i><em style="left:${pos(mid)}%"></em></div>
 <span>${fmt(low)} to ${fmt(high)}</span></div>`;
   })
   .join("")}</div>`;
}
export function showControls(root: HTMLElement) {
  const name = (stamp: string) =>
    new Date(stamp + "-01T00:00Z").toLocaleDateString("en-GB", {
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    });
  const dir = (v: boolean) => (v ? "Up" : "Flat or down");
  root.innerHTML = `<p class="gc-verdict">No improvement. Adding ice changed none of the ${f.calls.length} price direction calls.</p>
 <div class="gc-summary">
 <div class="gc-scores"><div><span>2023–25</span><span>Correct</span><span>Error · €/MWh</span></div>
 ${(["base", "ice"] as const).map((k, i) => `<div><b>${i ? "With ice" : "Without ice"}</b><strong>${count(k)}/${f.calls.length}</strong><b>${money(f.mae[i]!)}</b></div>`).join("")}
 <span>Direction accuracy ${((100 * count("ice")) / f.calls.length).toFixed(1)}% each</span></div>
 <div class="gc-matrix"><div class="gc-grid"><span></span>${"JFMAMJJASOND"
   .split("")
   .map((m) => `<span>${m}</span>`)
   .join("")}
 ${f.calls.map((c, i) => `${i % 12 === 0 ? `<b>${c.month.slice(0, 4)}</b>` : ""}<button type="button" aria-label="${name(c.month)}, both ${c.up === c.ice ? "correct" : "missed"}" class="${c.up === c.ice ? "gc-hit" : "gc-miss"}"></button>`).join("")}</div>
 <div class="gc-key"><span>Correct</span><span>Missed</span></div>
 <output aria-live="polite"></output></div></div>
 <div class="gc-intro"><h3>One more Yamal voyage to Asia</h3><a href="#chain">1–3 month study</a></div>
 <p>Excluding 2022 reverses the estimated price change. All ranges include zero.</p>
 <div class="gc-charts">${chart("ttf")}${chart("imports")}</div>
 <p class="gc-note">Adjusted for EU gas stocks, weather, pipeline imports, seasonality, year and recorded Yamal exports.</p>
 <details><summary>How we tested ice and Yamal</summary>
 <p>We replayed monthly Dutch gas prices with two Ridge models. Both used prices, shipments, the controls above and a 2022 indicator. Only one used the seven-day Arctic route opening forecast relative to normal. Each fit used earlier months only. Average absolute error is in €/MWh.</p>
 <p>Both models made the same calls in all three years (paired year test, p = ${f.p.toFixed(2)}). The replay uses revised monthly data that can arrive late. It measures historical performance, not live trading results.</p>
 <p>The Yamal checks measure changes per additional Asia-bound departure. The original study controlled for month, year and total voyages. We added closing stocks, heating and cooling degree days and pipeline imports from six suppliers. Removing pairs touching 2022 leaves ${report.outside.n} of ${report.full.n} months.</p>
 <p>Lines show approximate 95% intervals grouped by year and adjusted across six original or four new comparisons. Five to six years give limited precision. We chose this lag after seeing earlier results. Russian LNG imports cover only part of EU supply.</p>
 <p>Where EU totals were missing we summed available country reports. Some stocks are incomplete. Pipeline imports use reported gas less LNG.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gas-controls.md">Rules &amp; sources</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/web/data/gas-controls.json">All calls</a></details>`;
  const buttons = root.querySelectorAll<HTMLButtonElement>(".gc-grid button");
  function inspect(i: number) {
    const c = f.calls[i]!;
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    root.querySelector("output")!.textContent =
      name(c.month) + " · Both called " + dir(c.ice).toLowerCase() + " · Actual " + dir(c.up).toLowerCase();
  }
  buttons.forEach((b, i) => {
    b.onclick = () => inspect(i);
    b.onfocus = () => inspect(i);
  });
  inspect(f.calls.length - 1);
}
