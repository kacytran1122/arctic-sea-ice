import "@fontsource-variable/encode-sans/standard.css";
import "./pulse.css";
import history from "../data/gaspulse.json";
const keys = ["light", "heat", "lng", "wind", "pipe"] as const;
const horizons = ["1", "3", "7", "14"] as const;
type Single = (typeof keys)[number];
type Key = Single | "all";
type H = (typeof horizons)[number];
type Forecast = { issued: string; calls: Record<H, { signal: boolean; base: boolean }> };
type Log = {
  failed: boolean;
  blocked: number;
  checked: string;
  missing: Key[];
  close: string;
  calls: Record<string, { signals: Partial<Record<Key, Forecast>> }>;
  scores: Record<string, Partial<Record<H, { end: string; actual: boolean }>>>;
};
const signals = {
  light: [
    "Greenhouses",
    "Westland",
    "Nighttime light contrast. Clouds and street lighting can change the reading.",
    "https://worldview.earthdata.nasa.gov/",
    "NASA VIIRS",
  ],
  heat: [
    "Factory heat",
    "Ludwigshafen",
    "Nighttime temperature contrast near the chemical complex. Weather can mask plant activity.",
    "https://worldview.earthdata.nasa.gov/",
    "NASA VIIRS",
  ],
  lng: [
    "LNG anchorage",
    "Hammerfest",
    "Slow LNG tankers in three anchorage areas. A stop alone cannot confirm a shipping delay. The AIS archive has a gap in November 2026.",
    "https://kystdatahuset.kystverket.no/",
    "Kystverket AIS",
  ],
  wind: [
    "Wind revision",
    "North Sea",
    "Change in forecast wind speed for the same hours, measured 48 and 72 hours ahead.",
    "https://open-meteo.com/en/docs/previous-runs-api",
    "Open-Meteo GFS",
  ],
  pipe: [
    "Pipeline flow",
    "Dornum",
    "Two weeks of Norwegian gas flows into Germany. Publication delays mean the latest eligible day can be up to 65 days old.",
    "https://transparency.entsog.eu/",
    "ENTSOG",
  ],
};
const get = (s: string) => document.getElementById(s)!;
let live: Log | undefined;
let forward = ["#live", "#accuracy"].includes(location.hash);
let horizon: H = "7";
let selected: Single = "lng",
  period: H = "7";
let error = false;
const signed = (v: number) => (v > 0 ? "+" : "") + String(v);
const pct = (v: number, n: number) => ((100 * v) / n).toFixed(1) + "%";
const delta = (v: number, n: number) => (v > 0 ? "+" : "") + ((100 * v) / n).toFixed(1);
const fmt = (s: string) =>
  new Date(s.slice(0, 10) + "T00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const dir = (v: boolean) => (v ? "Up" : "Flat / down");
const buttons = document.querySelectorAll<HTMLButtonElement>(".switch button");
function counts(k: Key, t: H) {
  if (!forward) return history[k][t];
  let n = 0,
    base = 0,
    signal = 0;
  if (live)
    for (const [stamp, entry] of Object.entries(live.calls)) {
      const pair = entry.signals[k]?.calls[t],
        actual = live.scores[stamp]?.[t]?.actual;
      if (!pair || actual === undefined) continue;
      n++;
      base += Number(pair.base === actual);
      signal += Number(pair.signal === actual);
    }
  return { n, base, signal };
}
function forecast(k: Key, t: H) {
  return live?.calls[live.close]?.signals[k]?.calls[t];
}
const session = (h: H) => h + " session" + (h === "1" ? "" : "s");
function spark(t: H) {
  const points = history.all[t].curve as [string, number, number][];
  const vals = points.map((p) => p[1]);
  const hi = Math.max(...vals, 0) + 2,
    lo = Math.min(...vals, 0) - 2;
  const y = (v: number) => 10 + (130 * (hi - v)) / (hi - lo);
  const x = (i: number) => 4 + (i * 392) / (points.length - 1);
  const path = points.map(([, v], i) => (i ? "L" : "M") + x(i).toFixed(2) + " " + y(v).toFixed(2)).join("");
  const end = points.length - 1;
  return `<div id="graph"><svg viewBox="0 0 400 150" preserveAspectRatio="none" aria-hidden="true">
 <path d="M0 ${y(0)}H400" stroke="#b1cbd1" stroke-dasharray="4 5"/>
 <path d="${path} L396 ${y(0)} H4 Z" fill="#81e4c4" opacity=".12"/>
 <path d="${path}" stroke="#87f4cc" fill="none" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
 <line id="cursor" y1="0" y2="150" stroke="#f6d487" x1="396" x2="396"/>
 </svg>
 <input type="range" min="0" max="${end}" value="${end}" aria-label="Cumulative difference by settlement date"></div>
 <div class="axis"><span>${fmt(points[0]![0])}</span><span>${fmt(points[end]![0])}</span></div>`;
}
function detail() {
  const t = horizon;
  const { n, base, signal } = counts("all", t);
  const panel = get("plot");
  if (!forward) {
    panel.innerHTML = `<div class="meta">Net correct calls · ${session(t)}</div>
 <div class="value"><strong id="net">${signed(signal - base)}</strong><span id="when"></span></div>
 ${spark(t)}
 <div class="totals"><span>Seasonality <b id="season-count"></b></span><span>All five <b id="joint-count"></b></span></div>`;
    const slider = panel.querySelector("input")!;
    slider.oninput = () => {
      const i = slider.valueAsNumber;
      const [stamp, v, seasonal] = history.all[t].curve[i] as [string, number, number];
      get("season-count").textContent = seasonal + "/" + (i + 1);
      get("joint-count").textContent = seasonal + v + "/" + (i + 1);
      get("net").textContent = signed(v);
      get("when").textContent = "Through " + fmt(stamp);
      slider.setAttribute("aria-valuetext", fmt(stamp) + ", " + signed(v) + " net correct calls");
      const pos = String(4 + (392 * i) / Number(slider.max));
      get("cursor").setAttribute("x1", pos);
      get("cursor").setAttribute("x2", pos);
    };
    slider.dispatchEvent(new Event("input"));
  } else {
    const issued = live?.calls[live.close]?.signals.all?.issued;
    const f = forecast("all", t);
    const outcome = live?.scores[live.close]?.[t];
    panel.innerHTML = `<div class="meta">Live accuracy · ${session(t)}</div>
 <div class="value"><strong>${n ? pct(signal, n) : "Pending"}</strong><span>${n ? n + " scored" : ""}</span></div>
 <div class="totals"><span>Seasonality <b>${n ? base + "/" + n : "—"}</b></span><span>All five <b>${n ? signal + "/" + n : "—"}</b></span></div>
 <div class="meta">${issued && f ? `Locked ${fmt(issued)} · ${issued.slice(11, 16)} UTC` : "No combined call for this close"}</div>
 ${outcome && f ? `<small>Actual · ${dir(outcome.actual)}</small>` : ""}`;
  }
  get("rows")
    .querySelectorAll("button")
    .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.t === t)));
}
function inspect() {
  const [name, place, note, url, source] = signals[selected];
  const { n, base, signal } = counts(selected, period),
    f = forecast(selected, period);
  const a = n ? `${pct(base, n)} seasonal · ${pct(signal, n)} with signal · ${n} calls` : "No settled calls";
  get("inspect").innerHTML =
    `<b>${name} · ${session(period)}</b><p>${forward && f ? `Seasonal ${dir(f.base)} · With signal ${dir(f.signal)}<br>` : ""}${a}</p><a href="${url}">${source}</a> · ${place} · ${note}`;
  get("singles")
    .querySelectorAll("button")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.k === selected && b.dataset.t === period)),
    );
}
function singles() {
  get("singles").innerHTML =
    `<small>${forward ? "Direction" : "Gain (pp)"}</small>${horizons.map((t) => `<small>${t}</small>`).join("")}
 ${keys
   .map(
     (k) =>
       `<span>${signals[k][0]}</span>${horizons
         .map((t) => {
           const { n, base, signal } = counts(k, t),
             f = forecast(k, t);
           const v = forward ? (f ? dir(f.signal) : "—") : n ? delta(signal - base, n) : "—";
           return `<button data-k="${k}" data-t="${t}" class="${forward || signal === base ? "" : signal > base ? "pos" : "neg"}" aria-label="${signals[k][0]} · ${session(t)} · ${v}">${v}</button>`;
         })
         .join("")}`,
   )
   .join("")}`;
  get("singles")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          selected = b.dataset.k as Single;
          period = b.dataset.t as H;
          inspect();
        }),
    );
  inspect();
}
function render() {
  buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(i === Number(forward))));
  get("metric").textContent = forward ? "Latest forecast" : "Direction accuracy";
  get("range").textContent = forward
    ? live?.close
      ? "Close · " + fmt(live.close)
      : ""
    : "Jul 2025 – Dec 2026";
  const problem = error
    ? "Live feed unavailable"
    : !live
      ? "Checking feeds…"
      : live.failed
        ? "TTF feed unavailable"
        : live.blocked
          ? "Price revision under review"
          : Date.now() - Date.parse(live.checked) > 36 * 3600000
            ? "Check overdue"
            : live.missing.length
              ? "Missing " + live.missing.map((k) => signals[k as Single][0]).join(", ")
              : "";
  get("status").textContent = forward ? problem : "";
  get("checked").textContent = live
    ? `Checked ${fmt(live.checked)} · ${live.checked.slice(11, 16)} UTC`
    : problem;
  get("rows").innerHTML =
    `<div class="row labels"><span>Sessions</span><span>Seasonal</span><span>All five</span><span>${forward ? "Result" : "Gain (pp)"}</span></div>
 ${horizons
   .map((t) => {
     const { base, signal, n } = counts("all", t);
     const f = forecast("all", t),
       result = live?.scores[live.close]?.[t];
     const stat = (v: number) => `<span>${pct(v, n)}<i><b style="width:${pct(v, n)}"></b></i></span>`;
     return `<button class="row" data-t="${t}" aria-label="${session(t)} · seasonal ${forward ? (f ? dir(f.base) : "unavailable") : pct(base, n)} · all five ${forward ? (f ? dir(f.signal) : "unavailable") : pct(signal, n)} · ${forward ? (result ? dir(result.actual) : "pending") : delta(signal - base, n) + " percentage points"}"><strong>${t}</strong>${forward ? `<span>${f ? dir(f.base) : "—"}</span><span>${f ? dir(f.signal) : "—"}</span><span>${f ? (result ? dir(result.actual) : "Pending") : "—"}</span>` : `${stat(base)}${stat(signal)}<span class="${signal > base ? "pos" : "neg"}">${delta(signal - base, n)}</span>`}</button>`;
   })
   .join("")}`;
  get("rows").className = forward ? "forward" : "";
  get("rows")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          horizon = b.dataset.t as H;
          detail();
        }),
    );
  get("caption").textContent = forward
    ? "Forecasts use the latest completed close."
    : "Gain in percentage points. Results may reflect chance.";
  detail();
  singles();
}
buttons.forEach(
  (b, i) =>
    (b.onclick = () => {
      forward = i === 1;
      window.history.replaceState(null, "", forward ? "#live" : "#test");
      render();
    }),
);
get("retry").onclick = () => void check();
async function check() {
  try {
    const r = await fetch("/data/gaspulse.json", { cache: "no-store" });
    if (!r.ok) throw Error();
    live = (await r.json()) as Log;
    error = false;
  } catch {
    error = true;
  }
  get("retry").hidden = !error;
  if (forward) render();
  else
    get("checked").textContent = error
      ? "Live feed unavailable"
      : `Checked ${fmt(live!.checked)} · ${live!.checked.slice(11, 16)} UTC`;
}
render();
void check();
setInterval(() => {
  if (!document.hidden) void check();
}, 3600000);
