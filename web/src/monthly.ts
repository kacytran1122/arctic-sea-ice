import data from "../data/monthly-chain.json";
import { viewHead } from "./viewHead";
import "./monthly.css";

const fmt = (v: number, d = 2) => (v < 0 ? "−" : v > 0 ? "+" : "") + Math.abs(v).toFixed(d);
const labels = [
  ["10 percentage points less ice", "Open days"],
  ["1 more open day", "Asia voyages"],
  ["1 more Asia voyage", "Europe voyages"],
  ["1 fewer Europe voyage", "EU imports · million m³"],
  ["EU imports fall by 0.1 bn m³", "TTF · €/MWh"],
  ["EU imports fall by 0.1 bn m³", "JKM − TTF · €/MWh"],
] as const;
function rows(indices: number[], values: number[][]) {
  return indices
    .map((k, i) => {
      const [x, y] = labels[k]!;
      const [estimate, low, high] = values[i]! as [number, number, number];
      const digits = k === 1 ? 3 : k === 3 ? 1 : 2;
      return `<div class="ym-line"><div><span>${x}</span><b>${y}</b></div><strong>${fmt(estimate, digits)}</strong><span>${fmt(low, digits)} to ${fmt(high, digits)}</span></div>`;
    })
    .join("");
}
function interval(v: number[], label: string, n: number) {
  const [mid, l, h] = v as [number, number, number];
  return `<div class="ym-interval"><span>${label} · ${n} months</span><b>${fmt(mid, 1)}</b>
 <div aria-hidden="true"><i style="left:${50 + l / 1.4}%;width:${(h - l) / 1.4}%"></i><em style="left:${50 + mid / 1.4}%"></em></div>
 <small>95% interval &nbsp; ${fmt(l, 1)} to ${fmt(h, 1)}</small></div>`;
}
export function monthly(root: HTMLElement) {
  const years = [2019, 2020, 2021, 2022, 2023, 2024, 2025];
  const head =
    '<div class="ym-line ym-head"><small>Monthly comparison</small><small>Estimate</small><small>95% interval</small></div>';
  root.innerHTML = `${viewHead({
   id: "monthly-title",
   kicker: "Yamal LNG, 2019–2025",
   question: "Did Asia take supply from Europe?",
   verdict: "EU imports showed no clear decline.",
   note: `One more Asia-bound voyage coincided with ${Math.abs(data.steps[2]![0]!).toFixed(2)} fewer Europe-bound voyages.`,
 })}
 <div class="ym-study">
 <div><h3>Six checks · 2020–2025</h3>${head}${rows([0, 1, 2, 3, 4, 5], data.steps)}
 <p>Adjusted for month, year and total recorded Yamal departures.</p></div>
 <div class="ym-plot"><h3>EU imports of Russian LNG</h3><span>Estimated change · million m³ of gas</span>
 <div class="ym-scale"><span>−70</span><span>0</span><span>+70</span></div>
 ${interval(data.steps[6]!, "1 more Asia voyage", 72)}
 ${interval(data.volume, "100,000 m³ more LNG to Asia", 60)}
 <p>Both ranges include zero. A smaller share for Europe can follow from holding total shipments fixed.</p></div>
 </div>
 <div class="ym-inspect"><h3>Monthly records</h3><label>Year <select>${years.map((y) => `<option ${y === 2025 ? "selected" : ""}>${y}</option>`).join("")}</select></label></div>
 <div class="ym-bars"></div><div class="ym-read" aria-live="polite"></div>
 <details><summary>2019 coverage &amp; methods</summary>
 <p>2019 has no verified monthly Yamal split. These three checks use all 84 months with month and year controls only.</p>
 ${head}${rows([0, 4, 5], data.context)}
 <p>Ice averages four seas. Open days measure access within a month. TTF is Dutch gas. JKM tracks Asian LNG. EU imports include other Russian suppliers. Ships may arrive in a later month.</p>
 <p>We counted departures from <a href="https://zenodo.org/records/19571058">Zhou’s LNG-T3</a> in 2020–24 and <a href="https://chnl.no/news/yamal-lng-export-dynamics-in-2025-2026-and-preliminary-assessment-of-post-2027-logistical-capabilities/">CHNL</a> in 2025. Kildin transfers count only in the total. Vessel coverage varies. The 60-month check uses estimated cargo volumes and controls for total volume.</p>
 <p>We summed EU country reports for ${data.months.filter((m) => m.rebuilt).length} missing <a href="https://ec.europa.eu/eurostat/databrowser/view/nrg_ti_gasm/default/table?lang=en">Eurostat</a> totals. Intervals group months by year. With only five to seven years, uncertainty is hard to measure. These associations cannot prove diversions.</p>
 <a href="https://aegis.acer.europa.eu/chest/dataitems/1220/view">ACER prices</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/monthly-chain.md">Test rules</a></details>`;
  const year = root.querySelector("select")!;
  const chart = root.querySelector<HTMLElement>(".ym-bars")!;
  const read = root.querySelector<HTMLElement>(".ym-read")!;
  let pick = 8;
  function display() {
    const months = data.months.filter((r) => r.month.startsWith(year.value));
    chart.innerHTML = months
      .map((m, i) => {
        const name = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")[i];
        return `<button type="button" aria-label="${name} ${year.value}"><span>${m.total !== undefined && m.asia !== undefined && m.europe !== undefined ? `<i style="height:${m.europe * 3}px"></i><i style="height:${m.asia * 3}px"></i><i style="height:${(m.total - m.asia - m.europe) * 3}px"></i>` : "—"}</span>${name}</button>`;
      })
      .join("");
    const buttons = chart.querySelectorAll("button");
    function inspect(i: number) {
      pick = i;
      buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
      const m = months[i]!;
      read.innerHTML = `<b>${buttons[i]!.textContent!.replace("—", "")} ${year.value}</b>${m.total !== undefined && m.asia !== undefined && m.europe !== undefined ? `<span class="ym-eu">Europe <b>${m.europe}</b></span><span class="ym-as">Asia <b>${m.asia}</b></span>${year.value === "2025" ? `<span class="ym-k">Kildin <b>${m.total - m.asia - m.europe}</b></span>` : ""}<span><b>${m.total}</b> voyages</span>` : "<span>Monthly shipments unavailable</span>"}<span>Ice <b>${m.ice.toFixed(1)}%</b></span><span>Open <b>${m.days} days</b></span><span>EU <b>${(m.imports / 1000).toFixed(2)} bn m³</b></span><span>JKM − TTF <b>${fmt(m.spread)} €/MWh</b></span>`;
    }
    buttons.forEach((b, i) => (b.onclick = () => inspect(i)));
    inspect(pick);
  }
  year.onchange = display;
  display();
}
