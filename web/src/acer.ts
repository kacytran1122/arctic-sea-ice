import { barSelect } from "./barSelect";
import data from "../data/acer-spread.json";
import { viewHead } from "./viewHead";

const steps = [
  ["Less Arctic sea ice", "M2 17l6-12 4 7 3-4 7 9M2 20h20M6 14l3-3 2 3"],
  ["Northern Sea Route opens earlier", "M3 8h18M7 3v4m10-4v4M4 5h16v16H4zM8 13h3m2 0h3m-8 4h3"],
  [
    "More Yamal LNG shipments to Asia",
    "M2 14h20l-4 5H6zM5 14V9h4v5m1 0a3 3 0 0 1 6 0m0-1a2 2 0 0 1 4 0M7 9V5M3 22h18",
  ],
  ["Less Russian LNG reaches Europe", "M4 7q8-7 16 0v13H4zM4 8h16M4 16h16M8 8v8m8-8v8"],
  ["European gas prices rise", "M3 3v18h18M7 17v-4m5 4V9m5 8V5"],
];
const prices = Object.entries(data.spread);
const years = Object.keys(data.spread)
  .filter((m) => m.endsWith("-01"))
  .map((m) => m.slice(0, 4));
const peak = Math.max(...prices.map(([, v]) => Math.abs(v)));
const label = (m: string) =>
  new Date(m + "-01T00:00Z").toLocaleDateString("en-GB", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const euro = (v: number) => (v < 0 ? "−" : v > 0 ? "+" : "") + "€" + Math.abs(v).toFixed(2);
const correct = (y: string, k: "base" | "ice") =>
  data.rows.filter((r) => r.day.startsWith(y) && r[k] === r.actual).length;
function score(k: "base" | "ice", name: string, n: number) {
  return `<div class="method-line"><div>${name} <strong>${n} / ${data.rows.length}</strong><span>${((n * 100) / data.rows.length).toFixed(1)}%</span></div>
<div class="parts" aria-hidden="true">${data.rows.map((_, i) => `<i class="${i < n ? k : ""}"></i>`).join("")}</div></div>`;
}
export function study() {
  return `${viewHead({
    id: "spread-title",
    kicker: "Direction of JKM − TTF, Asian minus European gas, Aug–Oct 2020–2025",
    question: "Does Arctic ice predict the Asia–Europe gas spread?",
    verdict: "Ice didn’t beat seasonality.",
    note: `Ice was right ${data.hits} times out of ${data.rows.length}, seasonality ${data.base}.`,
  })}<div class="study-grid">
<div class="study-score">
${score("base", "Seasonality", data.base)}${score("ice", "Ice forecast", data.hits)}
<div class="switch year-choice" role="group" aria-label="Year">${data.years.map((y) => `<button type="button" data-season="${y}" title="Review ${y}">${y}</button>`).join("")}</div>
<div class="season-read" aria-live="polite"></div>
<p>Five summers tied. Seasonality won in 2024.</p>
</div>
<aside class="idea" aria-labelledby="idea-title"><h3 id="idea-title">Our hypothesis</h3>
<ol>${steps.map(([text, path]) => `<li><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg><span>${text}</span></li>`).join("")}</ol>
<p>We expect the Asian price (JKM) to fall relative to the European price (TTF).</p></aside>
</div>
<div class="price-history"><div class="plot-heading"><h3>Monthly JKM − TTF</h3>${barSelect("Month", prices.map(([m]) => label(m)))}<output id="history-read"></output></div>
<div class="ribbon" role="group" aria-label="Monthly spread in euros per megawatt-hour">
${years
  .map(
    (y) =>
      `<div>${prices
        .filter(([m]) => m.startsWith(y))
        .map(
          ([m, v]) =>
            `<button type="button" aria-label="${label(m)} ${euro(v)} per MWh" data-price="${m}" class="${v < 0 ? "west" : "east"}" style="--size:${(Math.abs(v) / peak) * 47}%"><i></i></button>`,
        )
        .join("")}</div>`,
  )
  .join("")}</div>
<div class="dates-axis">${years.map((y) => `<span>${y}</span>`).join("")}</div>
<div class="region-key"><span>Asia higher</span><span>Europe higher</span><a href="https://aegis.acer.europa.eu/chest/dataitems/1220/view">ACER · S&amp;P Global</a></div></div>
<details><summary>How we scored 18 forecasts</summary>
<p>We used 2019 to start the seasonal comparison. Seasonality predicts a rise when the spread rose in a majority of prior years for that month (up to five). Higher than usual opening odds predict a flat or falling spread.</p>
<p>Ice alone was right ${data.wins} times when seasonality was wrong. Seasonality alone was right ${data.losses} times. Six summers give us little evidence about future results. This checks prices, not the proposed shipment changes.</p>
<p><a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/acer-spread.md">Method and uncertainty</a> · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/web/data/acer-spread.json">All calls</a></p></details>`;
}
export function bindStudy(root: HTMLElement) {
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-season]");
  function pick(y: string) {
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.season === y)));
    const rows = data.rows.filter((r) => r.day.startsWith(y));
    root.querySelector(".season-read")!.innerHTML =
      `<table><thead><tr><th>${y}</th><th>Aug</th><th>Sep</th><th>Oct</th><th>Right</th></tr></thead><tbody>${(["base", "ice", "actual"] as const).map((k, i) => `<tr><th>${["Seasonality", "Ice", "Actual"][i]}</th>${rows.map((r) => `<td class="${k !== "actual" && r[k] !== r.actual ? "miss26" : ""}">${r[k] ? "Up" : "Down"}</td>`).join("")}<td>${k === "actual" ? "" : correct(y, k) + "/3"}</td></tr>`).join("")}</tbody></table>`;
  }
  buttons.forEach((b) => (b.onclick = () => pick(b.dataset.season!)));
  pick("2024");
  const bars = root.querySelectorAll<HTMLButtonElement>("[data-price]");
  const month = root.querySelector<HTMLSelectElement>(".price-history select")!;
  month.onchange = () => read(Number(month.value));
  function read(i: number) {
    const v = prices[i]![1];
    root.querySelector("output")!.textContent = euro(v) + "/MWh";
    month.value = String(i);
    bars.forEach((b, j) => {
      b.tabIndex = i === j ? 0 : -1;
      b.setAttribute("aria-pressed", String(i === j));
    });
  }
  bars.forEach((b, i) => {
    b.onfocus = b.onclick = b.onpointerenter = () => read(i);
    b.onkeydown = (e) => {
      const jump: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowDown: 12, ArrowUp: -12 };
      if (jump[e.key]) {
        e.preventDefault();
        bars[i + jump[e.key]!]?.focus();
      }
    };
  });
  read(prices.length - 1);
}
