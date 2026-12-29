import results from "../data/daily-ttf.json";
import "./dailyTTF.css";

const periods = ["1", "3", "7", "14"] as const;
type Count = { n: number; base: number; ice: number };
type Forecast = {
  issued: string;
  chart: string;
  directions: Record<string, { base: boolean; ice: boolean }>;
};
type Status = {
  checked: string;
  failed: boolean;
  blocked: number;
  calls: Record<string, Forecast>;
  scores: Record<string, Record<string, { actual: boolean; end: string }>>;
};
const fmt = (value: number) => value.toLocaleString("en-US");
const pct = (n: number, total: number) => ((100 * n) / total).toFixed(1) + "%";
const signed = (n: number) => (n > 0 ? "+" : "") + n.toFixed(1);
const date = (s: string) =>
  new Date(s.slice(0, 10) + "T00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const repo = "https://github.com/kacytran1122/arctic-sea-ice/blob/main/";
const direction = (v: boolean) => (v ? "Up" : "Flat / down");
function compare(year: string) {
  return periods
    .map((h) => {
      const r = results[h];
      const c: Count = year === "all" ? r : (r.years as Record<string, Count>)[year]!;
      const diff = c.ice - c.base;
      return `<div class="df-row"><strong>${h}<small>${fmt(c.n)} calls</small></strong>
 <div class="df-pair">${(["base", "ice"] as const).map((key) => `<div title="${c[key]} / ${c.n} correct"><span><i style="width:${pct(c[key], c.n)}"></i></span><b>${pct(c[key], c.n)}</b></div>`).join("")}</div>
 <strong class="${diff > 0 ? "df-positive" : diff < 0 ? "df-negative" : ""}">${signed((100 * diff) / c.n)}<small>${diff > 0 ? "+" : ""}${diff} hits</small></strong></div>`;
    })
    .join("");
}
function tracker(status: Status) {
  const entries = Object.entries(status.calls).sort(([a], [b]) => a.localeCompare(b));
  const last = entries.at(-1);
  if (!last) return "Waiting for the first completed session.";
  const [stamp, call] = last;
  const stale = Date.now() - Date.parse(status.checked) > 36 * 3600000;
  const flag = status.failed
    ? "Feed unavailable"
    : stale
      ? "Check overdue"
      : status.blocked
        ? "Price revision under review"
        : "Checked";
  return `<div class="df-head"><h3>Live forecasts</h3><span>${flag} · ${date(status.checked)}</span></div>
 <div class="df-live"><div class="df-cols"><span>Sessions</span><span>Season</span><span>+ Ice</span><span>Scored</span></div>
 ${periods
   .map((h) => {
     const settled = entries.filter(([key]) => status.scores[key]?.[h]);
     const cell = (key: "base" | "ice") => {
       const n = settled.filter(
         ([stamp, f]) => f.directions[h]![key] === status.scores[stamp]![h]!.actual,
       ).length;
       return `<span>${direction(call.directions[h]![key])}${settled.length ? `<small>${pct(n, settled.length)} · ${n}/${settled.length}</small>` : ""}</span>`;
     };
     return `<div class="df-cols"><b>${h}</b>${cell("base")}${cell("ice")}<span>${settled.length || "Pending"}</span></div>`;
   })
   .join("")}</div>
 <small>TTF close · ${date(stamp)} &nbsp; / &nbsp; Ice · ${date(call.chart)}</small>`;
}
export function showDailyTTF() {
  const root = document.getElementById("daily-ttf")!;
  const monthly = document.getElementById("dated")!;
  const buttons = document.querySelectorAll<HTMLButtonElement>("#frequency button");
  buttons.forEach(
    (btn, i) =>
      (btn.onclick = () => {
        root.hidden = i !== 0;
        monthly.hidden = i === 0;
        buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      }),
  );
  root.innerHTML = `<div class="df-head"><h3>Forecast accuracy</h3>
 <select aria-label="Backtest period"><option value="all">2020–2026</option>${Object.keys(results["1"].years)
   .reverse()
   .map((y) => `<option>${y}</option>`)
   .join("")}</select></div>
 <div class="df-chart"><div class="df-row df-legend"><span>Sessions</span><span><i></i>Season <i></i>+ Route ice</span><span>Gain (pp)</span></div>
 <div class="df-rows">${compare("all")}</div></div>
 <p class="df-finding">No clear advantage across the four horizons.</p>
 <section class="df-monitor" aria-live="polite">Checking saved calls…</section>
 <details><summary>How we score</summary>
 <p>Each forecast compares the next 1, 3, 7 or 14 trading sessions with the starting Dutch TTF futures close. Up means strictly higher. The daily series can change contracts.</p>
 <p>Both models learn from settled outcomes. The seasonal model uses time of year and weekday. The second adds the fraction of the Sabetta–Bering corridor covered by ice seven days earlier. Archived prices and operational ice charts can contain revisions.</p>
 <p>Training starts in October 2017. Replay ends 28 December 2026. Gain is the difference in percentage points. Overlapping forecasts share market moves. No horizon passed the four-test threshold. Annual paired p values in horizon order · ${periods.map((h) => results[h].p.toFixed(3)).join(" / ")}.</p>
 <p>Live directions lock after each available close. Accuracy appears under each direction once outcomes settle. Checks run every six hours. The monthly spot study is separate.</p>
 <a href="https://finance.yahoo.com/quote/TTF%3DF/history/">TTF futures</a> · <a href="https://nsidc.org/data/g02156/versions/1">IMS ice</a> · <a href="${repo}docs/daily-ttf.md">Rules</a> · <a href="${repo}data/daily-ttf-replay.json">Replay</a> · <a href="/data/daily-ttf.json">Live log</a></details>`;
  const select = root.querySelector("select")!;
  select.onchange = () => {
    root.querySelector(".df-rows")!.innerHTML = compare(select.value);
    root.querySelector(".df-finding")!.textContent =
      select.value === "all"
        ? "No clear advantage across the four horizons."
        : "Single year · overlapping forecasts.";
  };
  const monitor = root.querySelector(".df-monitor")!;
  async function poll() {
    try {
      const response = await fetch("/data/daily-ttf.json", { cache: "no-store" });
      if (!response.ok) throw Error();
      monitor.innerHTML = tracker(await response.json());
    } catch {
      monitor.textContent = "Live tracker unavailable. Retrying hourly.";
    }
  }
  void poll();
  window.setInterval(() => {
    if (!document.hidden) void poll();
  }, 3600000);
}
