import { barSelect } from "./barSelect";
import { study, bindStudy } from "./acer";
import "./spread.css";
import { shortDate, fullDate } from "./format";
import { dailyAnswer, inSeason, type Call } from "./spreadCalls";
import { viewHead } from "./viewHead";
type Hub = "ttf" | "jkm";
type Report = {
  series: Record<string, number>;
  checked: string;
  failed: boolean;
  asof?: Record<Hub, string>;
  calls: Record<string, Call>;
  privateQuotes?: Record<Hub, { asof: string; value: number }>;
};
const url = "https://www.oilpriceapi.com/live/";
function branch(r: Report, hub: Hub) {
  const west = hub === "ttf",
    q = r.privateQuotes?.[hub],
    asof = q?.asof ?? r.asof?.[hub];
  return `<div><span>${west ? "Westward" : "Eastward"}</span><h3>${west ? "Europe" : "Asia"}</h3>
<div>${west ? "Year-round navigation" : "Ice-dependent Arctic route"}</div>
<div class="flow-target">${west ? "European" : "Asian"} gas supply</div>
<a href="${url + (west ? "dutch-ttf-gas-price" : "jkm-lng-price")}">${west ? "Dutch TTF" : "Asian JKM"}</a>
${q ? `<b>${west ? "€" : "$"}${q.value.toFixed(2)} <small>/${west ? "MWh" : "MMBtu"}</small></b>` : ""}
<small>${asof ? "Quote · " + shortDate(asof.slice(0, 10)) : "Check source"}</small></div>`;
}
function chart(root: HTMLElement, series: Report["series"]) {
  const rows = Object.entries(series)
    .sort(([a], [b]) => a.localeCompare(b))
    .slice(-30);
  if (!rows.length) {
    root.textContent = "Waiting for a date with both gas prices and ECB FX.";
    return;
  }
  const max = Math.max(0.01, ...rows.map((r) => Math.abs(r[1])));
  root.innerHTML = `<div class="gap-value" aria-live="polite"></div>
<div class="gap-chart" role="group" aria-label="JKM less TTF in dollars per MMBtu">${rows.map(([d, v]) => `<button type="button" aria-label="${fullDate(d)}, ${v.toFixed(2)}" title="${shortDate(d)} · ${v.toFixed(2)}" style="--height:${(Math.abs(v) / max) * 47}%" class="${v < 0 ? "below" : "above"}"><i></i></button>`).join("")}</div>
<div class="axis26"><span>${shortDate(rows[0]![0])}</span><span>${rows.length} paired dates</span><span>${shortDate(rows.at(-1)![0])}</span></div>
${barSelect("Date", rows.map(([d]) => shortDate(d)))}`;
  const buttons = root.querySelectorAll("button");
  const day = root.querySelector("select")!;
  day.onchange = () => select(Number(day.value));
  function select(i: number) {
    const [d, v] = rows[i]!;
    root.querySelector(".gap-value")!.innerHTML =
      `<b>${v < 0 ? "−" : v > 0 ? "+" : ""}$${Math.abs(v).toFixed(2)}</b> / MMBtu <span>${v === 0 ? "Equal prices" : v > 0 ? "Asia higher" : "Europe higher"} · ${fullDate(d)}</span>`;
    buttons.forEach((b, k) => b.setAttribute("aria-pressed", String(i === k)));
    day.value = String(i);
  }
  buttons.forEach((b, i) => {
    b.onclick = b.onfocus = () => select(i);
    b.onkeydown = (e) => {
      if (["ArrowLeft", "ArrowRight"].includes(e.key)) {
        e.preventDefault();
        buttons[i + (e.key === "ArrowRight" ? 1 : -1)]?.focus();
      }
    };
  });
  select(rows.length - 1);
}

function calls(r: Report) {
  const all = Object.entries(r.calls).sort(([a], [b]) => a.localeCompare(b));
  const latest = all.at(-1);
  const score = (season: boolean) => {
    const rows = all.filter(([d, c]) => c.end && inSeason(d) === season);
    return `<tr><th>${season ? "Jul–Nov" : "Off-season"}</th>${(["correct", "up", "down"] as const).map((k) => `<td>${rows.length ? rows.filter(([, c]) => c[k]).length + "/" + rows.length : "—"}</td>`).join("")}</tr>`;
  };
  return `<div class="prediction26"><strong>7-day ice test</strong>${latest ? `<span>${latest[1].higher ? "Higher" : "Lower"} spread · ${fullDate(latest[1].target)}${inSeason(latest[0]) ? "" : " · Off-season"}</span>` : "No forecast yet"}</div>
<details><summary>Forecasts &amp; results</summary>
<table><thead><tr><th>Correct</th><th>Ice</th><th>Always up</th><th>Always down</th></tr></thead><tbody>${score(true)}${score(false)}</tbody></table>
<p>Above-normal opening odds predict a smaller JKM − TTF spread. We compare the first paired date 7–10 days ahead with the last pair before issue. A dash means no scored calls.</p>
${latest ? `<p>Issued ${fullDate(latest[0])} · Base ${shortDate(latest[1].base)} · Open odds ${(latest[1].p * 100).toFixed(2)}% vs ${(latest[1].normal * 100).toFixed(2)}% usual.</p>` : ""}
<a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gas-spread.md">Frozen test rules</a></details>`;
}
export function showSpread() {
  const root = document.getElementById("spread")!;
  if (!root.querySelector(".period-switch")) {
    root.innerHTML = `<div class="switch view-switch period-switch" role="group" aria-label="Spread view"><button data-span="backtest">Backtest</button><button data-span="daily">Daily</button></div>
 <div id="backtest-panel">${study()}</div><div id="daily-panel" hidden>Checking prices…</div>`;
    bindStudy(root);
    const choices = root.querySelectorAll<HTMLButtonElement>("[data-span]");
    function switchTo(name: string) {
      choices.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.span === name)));
      root.querySelector<HTMLElement>("#backtest-panel")!.hidden = name !== "backtest";
      const daily = root.querySelector<HTMLElement>("#daily-panel")!;
      daily.hidden = name !== "daily";
      if (!daily.hidden) void refreshDaily(daily);
    }
    choices.forEach((b) => (b.onclick = () => switchTo(b.dataset.span!)));
    switchTo(location.port === "8797" || location.search === "?view=daily" ? "daily" : "backtest");
  }
}
async function refreshDaily(root: HTMLElement) {
  try {
    const resp = await fetch("/data/gas-spread.json", { cache: "no-store" });
    if (!resp.ok) throw Error();
    const r: Report = await resp.json();
    const last = Object.keys(r.series).sort().at(-1);
    const stale =
      !last || Date.now() - Date.parse(last) > 3 * 86400000 || Date.now() - Date.parse(r.checked) > 86400000;
    root.innerHTML = `${viewHead({
      id: "daily-title",
      kicker: `JKM − TTF, daily, ${r.failed ? "feed interrupted" : stale ? "delayed data" : "matched dates"}`,
      question: "Does an easier eastbound route narrow Asia’s premium?",
      ...dailyAnswer(r.calls),
    })}
<div class="spread-layout"><div class="split26"><div class="origin26">Yamal LNG <strong>Sabetta</strong></div><div class="fork26" aria-hidden="true"></div><div class="legs26">${branch(r, "ttf")}${branch(r, "jkm")}</div></div>
<div class="compare26"><h3>Asia minus Europe, matched dates</h3><div class="bars26"></div></div></div>
${calls(r)}
<details><summary>Prices &amp; timing</summary><p>Quote dates can differ. Bars use only matching dates from OilPriceAPI. JKM in $/MMBtu minus TTF in €/MWh × <a href="https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/usd.xml">ECB dollars per euro</a> ÷ 3.41214. Quotes may have different collection times and delivery months.</p>
<p>Checked ${new Date(r.checked).toUTCString()}. The diagram shows possible supply paths. It does not measure cargo flows or account for import restrictions.</p></details>`;
    chart(root.querySelector(".bars26")!, r.series);
  } catch {
    root.innerHTML = "<p>Gas data unavailable. <button>Retry</button></p>";
    root.querySelector("button")!.onclick = () => void refreshDaily(root);
  }
}
setInterval(() => {
  const daily = document.getElementById("daily-panel");
  if (!document.hidden && location.hash === "#spread" && daily && !daily.hidden) void refreshDaily(daily);
}, 3600000);
