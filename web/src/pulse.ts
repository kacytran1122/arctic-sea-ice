import "@fontsource-variable/encode-sans/standard.css";
import "./pulse.css";
import history from "../data/gaspulse.json";
const keys = ["light", "heat", "lng", "wind", "pipe"] as const;
const horizons = ["1", "3", "7", "14"] as const;
type Key = (typeof keys)[number];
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
const modes = ["#test", "#live", "#accuracy"];
let mode = Math.max(0, modes.indexOf(location.hash));
let key: Key = "lng",
  h: H = "7";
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
  if (mode === 0) return history[k][t];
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
function cell(k: Key, t: H) {
  const { n, base, signal } = counts(k, t);
  const f = forecast(k, t);
  const v = mode === 1 ? (f ? (f.signal ? 1 : -1) : 0) : n ? ((signal - base) / n) * 100 : 0;
  const text = mode === 1 ? (f ? dir(f.signal) : "—") : n ? delta(signal - base, n) : "—";
  const strength = Math.min(1, Math.abs(v) / 5);
  const color = v > 0 ? "#006a58" : v < 0 ? "#a34723" : "#72847e";
  const shade = mode === 1 ? 16 : Math.round(8 + strength * 90);
  return `<button data-key="${k}" data-h="${t}" aria-label="${signals[k][0]}, ${t} sessions, ${text}${mode !== 1 && n ? " percentage points" : ""}" aria-pressed="${key === k && h === t}" style="--tone:${color};--shade:${shade}%;color:${shade >= 58 ? "white" : "#103733"}">${text}</button>`;
}
function select() {
  const [title, place, note, url, source] = signals[key];
  const { n, signal, base } = counts(key, h);
  const f = forecast(key, h);
  const bar = (title: string, count: number) =>
    `<div class="bar"><span>${title}</span><i><b style="width:${pct(count, n)}"></b></i><strong>${pct(count, n)}</strong><small>${count}/${n}</small></div>`;
  const issued = live?.calls[live.close]?.signals[key]?.issued;
  const score = live?.scores[live.close]?.[h];
  const liveInfo =
    f && issued
      ? `<div class="call"><span>Seasonality <b>${dir(f.base)}</b></span><span>With signal <b>${dir(f.signal)}</b></span><span>Outcome <b>${score ? dir(score.actual) : "Pending"}</b></span></div><small>Locked ${fmt(issued)} · ${issued.slice(11, 16)} UTC</small>`
      : "No locked call for this close.";
  get("inspect").innerHTML =
    `<div class="detail"><h2>${title} <span>/ ${h} session${h === "1" ? "" : "s"}</span></h2>
 ${mode === 1 ? liveInfo : n ? bar("Seasonality", base) + bar("With signal", signal) : "Awaiting settled calls."}</div>
 <div class="source"><a href="${url}">${source}</a> · ${place}<p>${note}</p></div>`;
  get("matrix")
    .querySelectorAll<HTMLButtonElement>("button")
    .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.key === key && b.dataset.h === h)));
}
function render() {
  buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(mode === i)));
  get("range").textContent =
    mode === 0
      ? "Jul 2025 – Dec 2026"
      : live?.close
        ? (mode === 1 ? "Close · " : "Through ") + fmt(live.close)
        : "";
  const m = get("matrix");
  m.className = mode === 1 ? "calls" : "";
  m.innerHTML = `<div class="corner">Sessions</div>${horizons.map((t) => `<div class="head">${t}</div>`).join("")}
 ${keys.map((k) => `<div class="label">${signals[k][0]}<small>${signals[k][1]}</small></div>${horizons.map((t) => cell(k, t)).join("")}`).join("")}`;
  m.querySelectorAll<HTMLButtonElement>("button").forEach(
    (b) =>
      (b.onclick = () => {
        key = b.dataset.key as Key;
        h = b.dataset.h as H;
        select();
      }),
  );
  const settled = keys.some((k) => horizons.some((t) => counts(k, t).n));
  get("footnote").innerHTML =
    mode === 1
      ? "Signal forecast · Each column counts trading sessions."
      : settled
        ? `<span>Accuracy vs seasonality · percentage points</span><span class="key"><i></i>Lower <i></i>Higher</span>`
        : "No settled forecasts yet. Scores appear after each horizon closes.";
  select();
}
buttons.forEach(
  (b, i) =>
    (b.onclick = () => {
      mode = i;
      window.history.replaceState(null, "", modes[i]!);
      render();
    }),
);
render();
async function check() {
  try {
    const r = await fetch("/data/gaspulse.json", { cache: "no-store" });
    if (!r.ok) throw Error();
    live = (await r.json()) as Log;
    const issue = live.failed
      ? "Price feed unavailable"
      : live.blocked
        ? "Price under review"
        : Date.now() - Date.parse(live.checked) > 36 * 3600000
          ? "Check overdue"
          : live.missing.length
            ? "Partial coverage"
            : "Checked";
    get("checked").textContent =
      issue + " · " + fmt(live.checked) + " " + live.checked.slice(11, 16) + " UTC";
    if (mode !== 0) render();
  } catch {
    get("checked").textContent = "Live feed unavailable";
    if (mode !== 0) get("footnote").textContent = "Could not refresh live scores.";
  }
}
void check();
setInterval(() => {
  if (!document.hidden) void check();
}, 3600000);
