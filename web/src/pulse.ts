import { bindCheckpoints, trialView, type Trial } from "./trial";
import { researchPaper, livePaper, type Book } from "./paper";
import "@fontsource-variable/encode-sans/standard.css";
import "./pulse.css";
import snapshot from "../../data/observatory/gaspulse.json";
import priorTest from "../data/early_reverse.json";
import { lastRefresh, nextPriceCheck, overdue, validResult, liveSummary } from "./pulseReporting";
import switching from "../data/selector.json";
import reverse from "../data/reverse.json";
import replay from "../data/daily_replay.json";
import cal from "../data/calibration.json";
import learned from "../data/accuracy.json";
import selective from "../data/selective.json";
import checkpoint from "../data/checkpoint.json";
import gate from "../data/confidence.json";
import regime from "../data/regime.json";
import hybrid from "../data/hybrid.json";
import physical from "../data/fundamentals.json";
import discovery from "../data/discovery.json";
import agent from "../data/agent.json";
import history from "../data/gaspulse.json";
const keys = ["light", "heat", "lng", "wind", "pipe"] as const;
const horizons = ["1", "3", "7", "14"] as const;
type Single = (typeof keys)[number];
type Key = Single | "all";
type H = (typeof horizons)[number];
type Forecast = { issued: string; calls: Record<H, { signal: boolean; base: boolean }> };
type Matched = {
  issued: string;
  contract: string;
  signal: boolean;
  confidence: number;
  hits: number;
  n: number;
  progress: number;
  target: string;
  suspended?: boolean;
  result?: { actual: boolean; end: string; checked: string };
};
const modelNames = { fixed: "Fixed", base: "Original", signal: "Adaptive", consensus: "Consensus" };
type Log = {
  trial252?: Trial;
  paper?: Book;
  paperFailed?: boolean;
  lastSuccess?: string;
  selector?: Record<
    string,
    {
      issued: string;
      choice: keyof typeof modelNames;
      signal: boolean;
      n: number;
      scores: { base: number; fixed: number; signal: number };
    }
  >;
  selectorFailed?: boolean;
  adaptive?: Record<string, { signal: boolean; issued: string; n: number; errors: number; state: string }>;
  adaptiveFailed?: boolean;
  reverse?: Record<string, { issued: string; signal: boolean }>;
  matched?: Record<string, Matched>;
  matchedFailed?: boolean;
  calibrationFailed?: boolean;
  accuracyFailed?: boolean;
  progress7?: Record<string, number | null>;
  agentFailed?: boolean;
  confidenceFailed?: boolean;
  overrideBlocked?: string;
  forwardTest?: {
    n: number;
    passes: boolean;
    signal: number;
    base: number;
    changed: number;
    gainCI: number[];
  };
  regimeFailed?: boolean;
  marketState?: { day: string; state: string };
  hybridFailed?: boolean;
  physicalFailed?: boolean;
  failed: boolean;
  blocked: number;
  blockedDates?: string[];
  checked: string;
  missing: Key[];
  close: string;
  calls: Record<
    string,
    {
      signals: Partial<Record<Key, Forecast>> & {
        calibration?: { signal: boolean | null; probability: number | null; confidence: number | null };
        accuracy?: { estimate: number; n: number; hits: number; issued: string; signal: boolean | null };
        confidence?: {
          issued: string;
          signal: boolean;
          base: boolean;
          physical: boolean | null;
          switched: boolean;
          wins: number;
          n: number;
          lower: number;
        };
        regime?: {
          issued: string;
          state: string;
          wins: number;
          n: number;
          selected: string;
          physical: boolean;
          base: boolean;
          signal: boolean;
        };
        hybrid?: { issued: string; signal: boolean; control: boolean; base: boolean };
        physical?: {
          issued: string;
          searched: string;
          votes: Record<string, boolean>;
          signal: boolean;
          base: boolean;
          inputs: Record<string, number>;
        };
        discovery?: {
          issued: string;
          searched: string;
          votes: Record<string, boolean>;
          signal: boolean;
          base: boolean;
        };
        agent?: {
          choice: Expert;
          votes: Record<Expert, boolean>;
          issued: string;
          calls: { "7": { signal: boolean } };
        };
      };
    }
  >;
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
const dir = (v: boolean) => (v ? "> 0%" : "≤ 0%");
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
 <path d="${path} L396 ${y(0)} H4 Z" fill="#8daaff" opacity=".12"/>
 <path d="${path}" stroke="#b5c7ff" fill="none" stroke-width="2.5" vector-effect="non-scaling-stroke"/>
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
    panel.innerHTML = `<div class="meta">Net correct forecasts · ${session(t)}</div>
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
      slider.setAttribute("aria-valuetext", fmt(stamp) + ", " + signed(v) + " net correct forecasts");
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
 <div class="value"><strong>${n ? pct(signal, n) : "TBA"}</strong><span>${n ? n + " scored" : ""}</span></div>
 <div class="totals"><span>Seasonality <b>${n ? base + "/" + n : "—"}</b></span><span>All five <b>${n ? signal + "/" + n : "—"}</b></span></div>
 <div class="meta">${issued && f ? `Issued ${fmt(issued)} · ${issued.slice(11, 16)} UTC` : "No combined forecast for this close"}</div>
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
  const a = n
    ? `${pct(base, n)} seasonal · ${pct(signal, n)} with signal · ${n} forecasts`
    : "No settled forecasts";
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
import seven from "../data/seven.json";
let five = location.hash === "#five";
const { full, original, early } = seven;
function fiveYears() {
  const { n, signal, base, up, gainCI } = full;
  const range = (ci: number[]) => ci.map((v) => v.toFixed(1)).join(" to ");
  const marker = (v: number) => 50 + v * 5;
  get("annual").innerHTML = `
 <div class="heading"><h2>Correct direction</h2><small>7 trading sessions</small></div>
 <div class="annual labels"><span>Year</span><span>Seasonal</span><span aria-hidden="true">50%</span><span>All five</span><span>N</span></div>
 ${Object.entries(seven.years)
   .map(([year, r]) => {
     const x = 50 + 3 * ((100 * r.base) / r.n - 50),
       y = 50 + 3 * ((100 * r.signal) / r.n - 50);
     return `<div class="annual"><b>${year}</b><span>${pct(r.base, r.n)}</span>
 <div class="track" aria-hidden="true"><i style="left:${Math.min(x, y)}%;width:${Math.abs(x - y)}%"></i><em style="left:${x}%"></em><em style="left:${y}%"></em></div>
 <b>${pct(r.signal, r.n)}</b><span>${r.n}</span></div>`;
   })
   .join("")}
 <div class="annual sum"><b>All</b><b>${pct(base, n)}</b><span></span><b>${pct(signal, n)}</b><b>${n.toLocaleString("en-US")}</b></div>
 <small>Always up ${pct(up, n)} &nbsp; · &nbsp; Always flat or down ${pct(n - up, n)}</small>`;
  get("verdict").innerHTML = `<div class="meta">Five signals · 2022–26</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} of ${n.toLocaleString("en-US")} correct</span></div>
 <h2>Inconclusive improvement</h2>
 <div>${signal - base} additional correct forecasts. The interval includes zero.</div>
 <div class="gain"><b>${delta(signal - base, n)} percentage points</b>
 <div class="track" aria-hidden="true"><i style="left:${marker(gainCI[0]!)}%;width:${(gainCI[1]! - gainCI[0]!) * 5}%"></i><em style="left:${marker((100 * (signal - base)) / n)}%"></em></div>
 <div class="axis"><span>−10</span><span>0</span><span>+10</span></div>
 <div class="meta">95% interval &nbsp; ${range(gainCI)} points</div></div>`;
  get("breakdown").innerHTML = [original, early, full]
    .map(
      (r, i) =>
        `<tr><th scope="row">${["Original", "Earlier", "Full"][i]}</th><td>${r.n}</td><td>${pct(r.signal, r.n)}<small>${range(r.hitCI)}%</small></td><td>${pct(r.base, r.n)}</td><td>${delta(r.signal - r.base, r.n)}<small>${range(r.gainCI)}</small></td><td>${pct(r.up, r.n)}</td><td>${pct(r.n - r.up, r.n)}</td></tr>`,
    )
    .join("");
}
fiveYears();

const names = {
  flat: "≤ 0%",
  return5: "5-session return",
  return21: "21-session return",
  vol5: "5-session volatility",
  vol21: "21-session volatility",
  gap5: "5-session gap",
  gap21: "21-session gap",
};
type Expert = keyof typeof names;
const options = Object.keys(names) as Expert[];
let research = !forward && !five && location.hash !== "#test";
function researchView() {
  const { n, hits, signal, base, gainCI } = agent;
  const scale = (count: number) => (((100 * count) / n - 50) * 10).toFixed(3) + "%";
  get("candidates").innerHTML = `
 <div class="heading"><h2>Individual signals</h2><small>2022–26 · 1,051 forecasts</small></div>
 <div class="expert labels"><span>Signal</span><span class="ticks"><span>50%</span><b>54%</b><span>60%</span></span><span>Correct</span></div>
 ${options
   .filter((k) => k !== "flat")
   .map(
     (k) =>
       `<div class="expert"><span>${names[k]}</span><div class="bar" aria-hidden="true"><i style="width:${scale(hits[k])}"></i></div><b>${pct(hits[k], n)}</b></div>`,
   )
   .join("")}
 <small>Dashed line · Always flat or down</small>`;
  get("decision").innerHTML = `<div class="meta">Agent accuracy · 7 sessions</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>${agent.passes ? "Cleared both tests" : "Below the benchmark"}</h2>
 <div>${base} right by always calling flat or down (${pct(base, n)}).</div>
 <div class="gain"><b>${delta(signal - base, n)} percentage points</b>
 <div class="track" aria-hidden="true"><i style="left:${50 + gainCI[0]! * 5}%;width:${(gainCI[1]! - gainCI[0]!) * 5}%"></i><em style="left:${50 + (500 * (signal - base)) / n}%"></em></div>
 <div class="axis"><span>−10</span><span>0</span><span>+10</span></div>
 <div class="meta">95% interval &nbsp; ${gainCI.map((v) => v.toFixed(1)).join(" to ")} points</div></div>
`;
}
researchView();

function discoveryView() {
  const { n, signal, base, gainCI, years } = discovery;
  get("searchChart").innerHTML =
    `<div class="heading"><h2>Correct direction</h2><small>2022–26 · 7 sessions</small></div>
 <div class="annual labels"><span>Year</span><span>Return</span><span>Gap (pp)</span><span>Model</span><span>N</span></div>
 ${Object.entries(years)
   .map(([y, r]) => {
     const gap = (100 * (r.signal - r.base)) / r.n;
     return `<div class="annual"><b>${y}</b><span>${pct(r.base, r.n)}</span><div class="diff ${gap < 0 ? "loss" : ""}" title="${delta(r.signal - r.base, r.n)} points"><i style="width:${Math.abs(gap) * 2}%"></i></div><b>${pct(r.signal, r.n)}</b><span>${r.n}</span></div>`;
   })
   .join("")}
 <div class="annual sum"><b>All</b><b>${pct(base, n)}</b><span>${delta(signal - base, n)}</span><b>${pct(signal, n)}</b><b>${n.toLocaleString("en-US")}</b></div>
 <small>21-session return model · Differences in percentage points</small>`;
  get("searchResult").innerHTML = `<div class="meta">Price model · majority vote</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>${base - signal} fewer correct forecasts</h2>
 <div class="meta">120 formulas · 3 selected monthly</div>
 <div class="gain"><b>${delta(signal - base, n)} percentage points</b>
 <div class="track" aria-hidden="true"><i style="left:${50 + gainCI[0]! * 2.5}%;width:${(gainCI[1]! - gainCI[0]!) * 2.5}%"></i><em style="left:${50 + (250 * (signal - base)) / n}%"></em></div>
 <div class="axis"><span>−20</span><span>0</span><span>+20</span></div>
 <div class="meta">95% interval &nbsp; ${gainCI.map((v) => v.toFixed(1)).join(" to ")} points</div></div>
 `;
}
discoveryView();

const family: Record<string, string> = {
  Storage: "EU gas storage",
  Heating: "Heating degree days",
  Pipeline: "Pipeline inflows",
  LNG: "LNG carrier arrivals",
};
function fundamentalsView() {
  const { n, signal, base, gainCI, hits, years } = physical;
  const x = (v: number) => (100 * ((v / n) * 100 - 40)) / 20;
  get("fundChart").innerHTML =
    `<div class="heading"><h2>Correct direction</h2><small>2022–26 · ${n.toLocaleString("en-US")} forecasts</small></div>
<div class="factor labels"><span>Model</span><div class="axis"><span>40%</span><span>50%</span><span>60%</span></div><span>Accuracy</span></div>
${[["21-session return", base], ["Fundamentals", signal], ...Object.entries(hits).map(([key, v]) => [family[key], v])].map(([name, v], i) => `<div class="factor ${i === 1 ? "ensemble" : ""}"><span>${name}</span><div class="meter" style="--ref:${x(base)}%" aria-hidden="true"><i style="width:${x(Number(v))}%"></i></div><b>${pct(Number(v), n)}</b></div>`).join("")}
<small>Dashed line · return benchmark on matched dates</small>`;
  get("fundResult").innerHTML = `<div class="meta">Fundamentals · 7 trading sessions</div>
<div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
<h2>Below the return benchmark</h2>
<div class="meta">24 candidate rules · 4 monthly selections</div>
<div class="gain"><b>${delta(signal - base, n)} percentage points</b><div class="track" aria-hidden="true"><i style="left:${50 + gainCI[0]! * 2.5}%;width:${(gainCI[1]! - gainCI[0]!) * 2.5}%"></i><em style="left:${50 + (250 * (signal - base)) / n}%"></em></div><div class="axis"><span>−20</span><span>0</span><span>+20</span></div><div class="meta">95% interval &nbsp; ${gainCI.map((v) => v.toFixed(1)).join(" to ")} points</div></div>
`;
  get("fundYears").innerHTML =
    `<div class="formula labels"><span>Year</span><span>Return</span><span>Model</span><span>N</span></div>${Object.entries(
      years,
    )
      .map(
        ([y, r]) =>
          `<div class="formula"><span>${y}</span><span>${pct(r.base, r.n)}</span><b>${pct(r.signal, r.n)}</b><span>${r.n}</span></div>`,
      )
      .join("")}`;
}
fundamentalsView();

function legacyStatus(log: Log, day: string) {
  return (log.blockedDates?.includes(day) ?? log.progress7?.[day] === null) ? "Suspended" : "TBA";
}
function unresolved(log: Log, rows: { day: string }[], total: number) {
  const suspended = rows.filter(
    (r) => !log.scores[r.day]?.["7"] && legacyStatus(log, r.day) === "Suspended",
  ).length;
  return (
    [total > suspended ? total - suspended + " pending" : "", suspended ? suspended + " suspended" : ""]
      .filter(Boolean)
      .join(" · ") || "0 pending"
  );
}

function discoveryLedger(log: Log, kind: "physical" | "discovery") {
  const fundamental = kind === "physical";

  const box = get(kind + "Ledger");
  const calls = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, entry]) => {
      const v = entry.signals[kind];
      return v ? [{ day, v, actual: log.scores[day]?.["7"] }] : [];
    });
  const latest = calls[0];
  if (!latest) {
    box.textContent = "Forecast · TBA";
    return;
  }
  const done = calls.filter((r) => r.actual);
  const rate = (k: "signal" | "base") =>
    done.length ? pct(done.filter((c) => c.v[k] === c.actual!.actual).length, done.length) : "—";
  const all = [...new Set(calls.flatMap((c) => Object.keys(c.v.votes)))];
  const row = (key: string) => {
    const scored = done.filter((c) => Object.hasOwn(c.v.votes, key));
    const hits = scored.filter((c) => c.v.votes[key] === c.actual!.actual).length;
    const call = latest.v.votes[key];
    const clean = key.replace(/[^A-Za-z0-9 ]/g, "");
    const [id, op, lag] = clean.split(" ");
    const observed = log.calls[latest.day]?.signals.physical?.inputs[id!];
    const units: Record<string, string> = {
      Storage: "bcm",
      Heating: "HDD",
      Pipeline: "GWh/day",
      LNG: observed === 1 ? "arrival" : "arrivals",
    };
    const value =
      observed === undefined || call === undefined
        ? ""
        : `<small>${(id === "Storage" ? observed / 1000 : observed).toFixed(id === "LNG" ? 0 : 1)} ${units[id!]}</small>`;
    const safe = fundamental ? `${family[id!] ?? id}${value}<small>Rule · ${op} lag ${lag}</small>` : clean;
    return `<div class="formula"><span>${safe}</span><b>${call === undefined ? "—" : dir(call)}</b><span>${scored.length ? hits + " / " + scored.length : "—"}</span><span>${scored.length ? pct(hits, scored.length) : "—"}</span></div>`;
  };
  const older = all.filter((k) => !Object.hasOwn(latest.v.votes, k));
  const header =
    '<div class="formula labels"><span>Signal</span><span>Forecast</span><span>Correct</span><span>Accuracy</span></div>';
  box.innerHTML = `<div class="heading"><h2>${fundamental ? "Fundamentals" : "Price indicators"} · 7 sessions</h2><small>${done.length} scored · ${unresolved(log, calls, calls.length - done.length)}</small></div>
 <div class="scoreline"><span>Model accuracy <b>${rate("signal")}</b></span><span>Benchmark accuracy <b>${rate("base")}</b></span><span>Latest forecast <b>${dir(latest.v.signal)}</b></span></div>
 <div class="logrow labels"><span>Close</span><span>Model</span><span>Actual</span><span>Result</span></div>
 ${calls
   .slice(0, 20)
   .map(
     ({ day, v, actual }) =>
       `<div class="logrow"><span>${fmt(day)}</span><span>${dir(v.signal)}<small>21-session model · ${dir(v.base)}</small></span><span>${actual ? dir(actual.actual) : "—"}<small>${actual ? fmt(actual.end) : ""}</small></span>${!actual ? legacyStatus(log, day) : v.signal === actual.actual ? '<b class="pos">Correct</b>' : '<b class="neg">Incorrect</b>'}</div>`,
   )
   .join("")}
 <div class="heading picks"><h2>${fundamental ? "Fundamental signals" : "Price signals"}</h2><small>Close · ${fmt(latest.day)}</small></div>
 ${header}${Object.keys(latest.v.votes).map(row).join("")}
 <small>Selected ${fmt(latest.v.searched)} · Issued ${fmt(latest.v.issued)} at ${latest.v.issued.slice(11, 16)} UTC</small>
 ${older.length ? `<details><summary>Past selections</summary>${header}${older.map(row).join("")}</details>` : ""}
 <details><summary>Signal definitions</summary>${fundamental ? `<p>Three of four signals must point up. A tie means flat or down. We count only settled calls for each rule. Lag counts complete readings. We measure storage in billion cubic metres, heating in degree days and weekly flow changes in GWh/day.</p><p>Heating and LNG activity cover seven days ending three days before the close. Ship positions show visits. We don’t know cargo size.</p>` : `<p>Each rule compares two periods. If the condition holds, we call up. Drift is the average daily log return. Breadth is the share of up days. Volatility tracks how much returns vary. Efficiency divides net change by total movement.</p>`}<a href="/data/gaspulse.json">Forecast log</a></details>`;
}

function hybridView() {
  const { n, signal, control, base, years, changed, corrected, gainCI, controlCI } = hybrid;
  const scale = (v: number) => 1000 * (v / n - 0.5);
  const metrics: [string, number][] = [
    ["21-session return", base],
    ["Combined model", signal],
    ["Price ensemble", control],
    ["Fundamentals", physical.signal],
  ];
  get("modelComparison").innerHTML =
    `<div class="heading"><h2>Correct direction</h2><small>2022–26 · ${n.toLocaleString("en-US")} forecasts</small></div>
 <div class="factor labels"><span>Model</span><div class="axis"><span>50%</span><span>55%</span><span>60%</span></div><span>Accuracy</span></div>
 ${metrics.map(([name, v], i) => `<div class="factor ${i === 1 ? "ensemble" : ""}"><span>${name}</span><div class="meter" aria-hidden="true" style="--ref:${scale(base)}%"><i style="width:${scale(v)}%"></i></div><b>${pct(v, n)}</b></div>`).join("")}
 <div class="changes"><b>${changed} forecasts differed from the benchmark</b>
 <div class="split" aria-hidden="true"><i style="width:${pct(corrected, changed)}"></i></div>
 <div class="heading"><span class="pos">${corrected} errors corrected</span><span class="neg">${changed - corrected} errors introduced</span></div></div>`;
  get("hybridResult").innerHTML = `<div class="meta">Combined model · 7 trading sessions</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>${delta(signal - base, n)} percentage points</h2>
 <div class="meta">Relative to the 21-session return model</div>
 <div class="gain"><div class="track" aria-hidden="true"><i style="left:${50 + gainCI[0]! * 5}%;width:${(gainCI[1]! - gainCI[0]!) * 5}%"></i><em style="left:${50 + (500 * (signal - base)) / n}%"></em></div>
 <div class="axis"><span>−10</span><span>0</span><span>+10</span></div>
 <div class="meta">95% interval &nbsp; ${gainCI.map((v) => v.toFixed(1)).join(" to ")} points</div></div>
 `;

  get("increment").innerHTML =
    `<p>Adding fundamentals to the price ensemble changed accuracy by ${delta(signal - control, n)} percentage points (95% interval ${controlCI.map((v) => v.toFixed(1)).join(" to ")}).</p>`;
  get("hybridYears").innerHTML =
    `<div class="formula labels"><span>Year</span><span>Benchmark</span><span>Combined</span><span>N</span></div>${Object.entries(
      years,
    )
      .map(
        ([y, r]) =>
          `<div class="formula"><span>${y}</span><span>${pct(r.base, r.n)}</span><b>${pct(r.signal, r.n)}</b><span>${r.n}</span></div>`,
      )
      .join("")}`;
}
hybridView();

function hybridLedger(log: Log) {
  const box = get("hybridLedger");
  const forecasts = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, entry]) => {
      const forecast = entry.signals.hybrid;
      return forecast ? [{ day, forecast, result: log.scores[day]?.["7"] }] : [];
    });
  const latest = forecasts[0];
  if (!latest) {
    box.textContent = "Forecast · TBA";
    return;
  }
  const settled = forecasts.filter((c) => c.result);
  const labels = { signal: "Combined model", control: "Price ensemble", base: "21-session return" };
  const pending = forecasts.length - settled.length;
  box.innerHTML = `<div class="heading"><h2>Seven-session outlook</h2><small>Reference close · ${fmt(latest.day)}</small></div>
 ${latest.day !== log.close ? "<p>No combined forecast for the latest close.</p>" : ""}
 <div class="formula labels"><span>Model</span><span>Forecast</span><span>Correct</span><span>Accuracy</span></div>
 ${(Object.keys(labels) as (keyof typeof labels)[])
   .map((k) => {
     const hits = settled.filter((c) => c.forecast[k] === c.result!.actual).length;
     return `<div class="formula"><span>${labels[k]}</span><b>${dir(latest.forecast[k])}</b><span>${settled.length ? hits + " / " + settled.length : "—"}</span><span>${settled.length ? pct(hits, settled.length) : "—"}</span></div>`;
   })
   .join("")}
 <small>Issued ${fmt(latest.forecast.issued)} · ${latest.forecast.issued.slice(11, 16)} UTC</small>
 <div class="heading picks"><h2>Combined forecast history</h2><small>${settled.length} settled · ${unresolved(log, forecasts, pending)}</small></div>
 <div class="logrow labels"><span>Close</span><span>Forecast</span><span>Actual</span><span>Result</span></div>
 ${forecasts
   .slice(0, 20)
   .map(
     ({ day, forecast, result }) =>
       `<div class="logrow"><span>${fmt(day)}</span><span>${dir(forecast.signal)}</span><span>${result ? dir(result.actual) : "—"}<small>${result ? fmt(result.end) : ""}</small></span>${!result ? legacyStatus(log, day) : result.actual === forecast.signal ? '<b class="pos">Correct</b>' : '<b class="neg">Incorrect</b>'}</div>`,
   )
   .join("")}
 <small>Return direction after seven trading sessions · <a href="/data/gaspulse.json">Full log</a></small>`;
}

const stateName = (state: string) =>
  (state.startsWith("positive") ? "Positive" : "Nonpositive") +
  " · " +
  (state.endsWith("elevated") ? "Elevated" : "Normal");
function regimeView() {
  const { signal, base, n, states, changed, corrected, gainCI, years } = regime;
  const row = (label: string, r: (typeof states)["positive-normal"]) =>
    `<div class="regrow"><span>${label}</span><span>${pct(r.base, r.n)}</span><span>${pct(r.physical, r.n)}</span><b>${pct(r.signal, r.n)}</b></div>`;
  const heading = (name: string) =>
    `<div class="regrow labels"><span>${name}</span><span>Price</span><span>Fund.</span><span>Selector</span></div>`;
  get("regimeChart").innerHTML =
    `<div class="heading"><h2>Correct direction</h2><small>2022–26 · ${n.toLocaleString("en-US")} forecasts</small></div>
 ${heading("Return · Volatility")}${Object.entries(states)
   .map(([key, r]) => row(stateName(key), r))
   .join("")}
 <div class="overall">${row("All regimes", regime)}</div>
 <div class="changes"><b>${changed} changes to the price forecast</b>
 <div class="split" aria-hidden="true"><i style="width:${pct(corrected, changed)}"></i></div>
 <div class="heading"><span class="pos">${corrected} errors corrected</span><span class="neg">${changed - corrected} errors introduced</span></div></div>`;
  get("allocation").innerHTML =
    `<div class="regrow labels"><span>Return · Volatility</span><span>Price</span><span>Fund.</span><span>N</span></div>${Object.entries(
      states,
    )
      .map(
        ([key, r]) =>
          `<div class="regrow"><span>${stateName(key)}</span><span>${pct(r.n - r.preferred, r.n)}</span><span>${pct(r.preferred, r.n)}</span><b>${r.n}</b></div><div class="split allocation" aria-hidden="true"><i style="width:${pct(r.n - r.preferred, r.n)}"></i></div>`,
      )
      .join(
        "",
      )}<small>Price selected for ${n - regime.preferred} forecasts · Fundamentals selected for ${regime.preferred}</small>`;
  get("regimeYears").innerHTML =
    heading("Year") +
    Object.entries(years)
      .map(([key, r]) => row(key, r))
      .join("");
  get("regimeResult").innerHTML = `<div class="meta">Regime selector · 7 trading sessions</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>${delta(signal - base, n)} percentage points</h2>
 <div class="meta">Relative to the 21-session return model</div>
 <div class="gain"><div class="track" aria-hidden="true"><i style="left:${50 + gainCI[0]! * 5}%;width:${(gainCI[1]! - gainCI[0]!) * 5}%"></i><em style="left:${50 + (500 * (signal - base)) / n}%"></em></div>
 <div class="axis"><span>−10</span><span>0</span><span>+10</span></div>
 <div class="meta">95% interval &nbsp; ${gainCI.map((v) => v.toFixed(1)).join(" to ")} points</div></div>
 `;
}
regimeView();

function regimeLedger(log: Log) {
  const box = get("regimeLedger");
  const calls = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, c]) => {
      const v = c.signals.regime;
      return v ? [{ day, v, result: log.scores[day]?.["7"] }] : [];
    });
  const latest = calls[0];
  const state = log.marketState;
  const headline = `<div class="heading"><h2>Market regime</h2><small>${state ? fmt(state.day) : ""}</small></div>
 ${state ? `<div class="scoreline"><span>21-session return <b>${state.state.startsWith("positive") ? "> 0%" : "≤ 0%"}</b></span><span>Volatility <b>${state.state.endsWith("elevated") ? "Elevated" : "Normal"}</b></span></div>` : ""}`;
  if (!latest) {
    box.innerHTML =
      headline +
      `<p>${log.regimeFailed && log.blocked ? "The starting price changed. We skipped the call." : "Forecast · TBA"}</p><small>We check after seven closes.</small>`;
    return;
  }
  const done = calls.filter((c) => c.result);
  const labels = { signal: "Regime selector", base: "Price", physical: "Fundamentals" };
  box.innerHTML =
    headline +
    `<div class="heading picks"><h2>Latest selection · ${latest.v.selected === "price" ? "Price" : "Fundamentals"}</h2><small>${fmt(latest.day)}</small></div>
 <small>Settled disagreements · Price ${latest.v.n - latest.v.wins} correct · Fundamentals ${latest.v.wins} correct</small>
 <div class="formula labels"><span>Model</span><span>Forecast</span><span>Correct</span><span>Accuracy</span></div>
 ${(Object.keys(labels) as (keyof typeof labels)[])
   .map((k) => {
     const hits = done.filter((c) => c.v[k] === c.result!.actual).length;
     return `<div class="formula"><span>${labels[k]}</span><b>${dir(latest.v[k])}</b><span>${done.length ? hits + " / " + done.length : "—"}</span><span>${done.length ? pct(hits, done.length) : "—"}</span></div>`;
   })
   .join("")}
 <small>Issued ${fmt(latest.v.issued)} · ${latest.v.issued.slice(11, 16)} UTC</small>
 <div class="heading picks"><h2>Forecast history</h2><small>${done.length} settled · ${unresolved(log, calls, calls.length - done.length)}</small></div>
 <div class="logrow labels"><span>Close</span><span>Forecast</span><span>Actual</span><span>Result</span></div>
 ${calls
   .slice(0, 20)
   .map(
     ({ day, v, result }) =>
       `<div class="logrow"><span>${fmt(day)}<small>${stateName(v.state)}</small></span><span>${dir(v.signal)}<small>${v.selected === "price" ? "Price" : "Fundamentals"}</small></span><span>${result ? dir(result.actual) : "—"}</span>${!result ? legacyStatus(log, day) : result.actual === v.signal ? '<b class="pos">Correct</b>' : '<b class="neg">Incorrect</b>'}</div>`,
   )
   .join("")}
 <small>Seven-session forecasts · <a href="/data/gaspulse.json">Full log</a></small>`;
}

function checkpointView() {
  const { curve, blocks, exceeded } = checkpoint.all;
  const latest = blocks[0]!;
  const { n, signal, hitCI, base, changed } = latest;
  const last = curve.length - 1;
  const x = (i: number) => 6 + (388 * i) / last;
  const y = (rate: number) => 8 + (100 - rate) * 1.5;
  const sparse = learned.curve
    .map(([k], i) => (k! < 30 ? `<rect x="${x(i)}" y="7" width=".55" height="152" fill="#ffecd0"/>` : ""))
    .join("");
  const filtered = learned.curve
    .map(
      ([issued, hits], i) => (i ? "L" : "M") + x(i).toFixed(2) + " " + y((100 * hits!) / issued!).toFixed(2),
    )
    .join("");
  const path = curve
    .map((p, i) => (i ? "L" : "M") + x(i).toFixed(2) + " " + y((100 * Number(p[3])) / n).toFixed(2))
    .join("");
  get("rolling").innerHTML =
    `<div class="heading"><h2>Rolling accuracy</h2><small>252 sessions per window</small></div>
 <div class="plotLegend"><span>Selective</span><span class="allDates">All dates</span><span>57.2% target</span></div>
 <div class="plotArea"><div class="ticksY"><span>100%</span><span>50%</span><span>0%</span></div>
 <div class="trace"><svg viewBox="0 0 400 166" preserveAspectRatio="none" aria-hidden="true">
 ${sparse}<path d="M0 8H400 M0 83H400 M0 158H400" stroke="#e0e3ee"/>
 <path d="M0 ${y(57.2)}H400" stroke="#b64e22" stroke-width="1.8" stroke-dasharray="5 4"/>
 <path d="${path}" stroke="#8d97b2" fill="none" stroke-width="1.6" vector-effect="non-scaling-stroke"/>
 <path d="${filtered}" stroke="#304ac5" fill="none" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
 <line id="marker" y1="0" y2="166" stroke="#7480ad"/><circle id="pin" r="5" fill="#304ac5" stroke="white" stroke-width="2"/>
 </svg><input type="range" min="0" max="${last}" value="${last}" aria-label="Inspect a historical forecast window"></div></div>
 <div class="plotDates"><span>${fmt(String(curve[0]![1]))}</span><span>${fmt(latest.last)}</span></div>
 <div class="readout"><span id="selectedDates"></span><b id="selectedScore"></b></div>
 <small id="winCounts"></small><small><span class="thinKey"></span>Fewer than 30 forecasts in ${learned.thin} windows</small>`;
  const slider = get("rolling").querySelector("input")!;
  slider.oninput = () => {
    const i = slider.valueAsNumber;
    const p = curve[i]!;
    const [issued, hits] = learned.curve[i]!;
    const rate = pct(hits!, issued!);
    get("winCounts").textContent =
      hits +
      " / " +
      issued +
      " correct · " +
      (252 - issued!) +
      " abstentions · All dates " +
      pct(Number(p[3]), n) +
      (issued! < 30 ? " · Small sample" : "");
    const dates = fmt(String(p[0])) + " – " + fmt(String(p[1]));
    get("selectedDates").textContent = dates;
    get("selectedScore").textContent = rate;
    slider.setAttribute("aria-valuetext", dates + ", " + rate);
    for (const key of ["x1", "x2"]) get("marker").setAttribute(key, String(x(i)));
    get("pin").setAttribute("cx", String(x(i)));
    get("pin").setAttribute("cy", String(y((100 * hits!) / issued!)));
  };
  slider.dispatchEvent(new Event("input"));
  get("checkpoint").innerHTML = `<div class="meta">Latest historical window</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n} correct</span></div>
 <div class="meta">${fmt(latest.start)} – ${fmt(latest.last)}</div>
 <div class="gain"><div class="heading"><span>95% interval</span><b>${hitCI.map((v) => v.toFixed(1) + "%").join(" – ")}</b></div>
 <div class="heading"><span>Price model</span><b>${pct(base, n)}</b></div>
 <div class="heading"><span>Fundamental overrides</span><b>${changed}</b></div></div>
 <div class="meta">Above target · Tied with price</div>
 `;
  const s = learned;
  get("calPlot").innerHTML = `<div><h2>Confidence vs. accuracy</h2>
${["Raw confidence", "Calibrated", "Actual accuracy"]
  .map((label, i) => {
    const v = [cal.raw, cal.probability, s.hits / s.issued][i]!;
    return `<div class="calbar"><span>${label}</span><i><em style="width:${100 * v}%"></em></i><b>${pct(v, 1)}</b></div>`;
  })
  .join("")}</div>
<div><h2>Probability error</h2><div class="heading"><span>Brier score · lower is better</span><b>${cal.before.toFixed(4)} vs. ${cal.after.toFixed(4)}</b></div><small>Calibration reduced error in ${cal.improved} / ${curve.length} windows.</small><small id="calWindow"></small></div>`;
  const refreshCal = () => {
    const [, , before, after] = cal.curve[slider.valueAsNumber]!;
    get("calWindow").textContent =
      "Selected window · Raw " + before!.toFixed(3) + " · Calibrated " + after!.toFixed(3);
  };
  slider.addEventListener("input", refreshCal);
  refreshCal();
  get("selectStats").innerHTML =
    `<div class="formula labels"><span>Filter</span><span>Accuracy</span><span>Coverage</span><span>Above 57.2%</span></div>
${[
  ["Past accuracy", s.hits, s.issued, s.exceeded],
  ["Challenger", cal.hits, cal.issued, cal.exceeded],
  ["Strength", selective.hits, selective.issued, selective.exceeded],
  ["None", s.base, s.n, exceeded],
]
  .map(
    ([name, h, k, w]) =>
      `<div class="formula"><span>${name}</span><b>${pct(Number(h), Number(k))}</b><span>${pct(Number(k), s.n)}</span><span>${w} / ${curve.length}</span></div>`,
  )
  .join("")}
<p>The challenger reversed ${cal.changed} calls. Mean confidence ${pct(cal.confidence, 1)} · Accuracy ${pct(cal.hits, cal.issued)}.</p><p>95% interval for accuracy · ${s.ci.map((v) => v.toFixed(1) + "%").join(" to ")}. Gain over all dates · ${s.gain.map((v) => v.toFixed(1)).join(" to ")} percentage points. The gain could be luck.</p>`;
  get("selectResult").innerHTML = `<div class="meta">Selective accuracy · 2022–26</div>
 <div class="value"><strong>${pct(s.hits, s.issued)}</strong><span>${s.hits} / ${s.issued} correct</span></div>
 <h2>We missed the target in 431 windows</h2>
 <div class="gain">
 <div class="heading"><span>Calibrated confidence</span><b>${pct(cal.probability, 1)}</b></div>
 <div class="heading"><span>Days with calls</span><b>${pct(s.issued, s.n)}</b></div>
 <div class="heading"><span>Windows above 57.2%</span><b>${s.exceeded} / ${curve.length}</b></div></div>
 <button id="openLive">View live forecasts</button>`;
  get("openLive").onclick = () => buttons[3]!.click();
  get("blocks").innerHTML = blocks
    .slice()
    .reverse()
    .map(
      (b) =>
        `<div class="period"><span>${fmt(b.start)} – ${fmt(b.last)}</span><div class="meter" aria-hidden="true" style="--ref:57.2%"><i style="width:${pct(b.signal, n)}"></i></div><b>${pct(b.signal, n)}</b></div>`,
    )
    .join("");
  get("coverage").innerHTML =
    `<div class="formula labels"><span>Sample</span><span>Dates</span><span>Latest 252</span><span>Above target¹</span></div>${Object.entries(
      checkpoint,
    )
      .map(
        ([key, p]) =>
          `<div class="formula"><span>${key === "all" ? "All dates" : key === "original" ? "Original" : "Matched"}</span><span>${p.origins.toLocaleString("en-US")}</span><b>${pct(p.blocks[0]!.signal, n)}</b><span>${pct(p.exceeded, p.curve.length)}</span></div>`,
      )
      .join("")}
 <small>¹ Share of overlapping windows above 57.2%.</small>
 <p>Latest window · ${latest.fallback} price-only forecasts. Final outcome on ${fmt(latest.end)}.</p>`;
}
checkpointView();
function dailyReplay() {
  const groups = [
    ["exact", "52.1% · Both directions"],
    ["lower", "52.1% · Flat or down"],
    ["nearby", "50% to <55%"],
    ["all", "All calls"],
  ] as const;
  const dates = checkpoint.all.curve;
  const last = dates.length - 1;
  const box = get("dailyReplay");
  box.innerHTML = `<div class="heading"><h2>Accuracy by confidence</h2><small>Daily model · 2022–26</small></div>
 <div class="dailyGrid"><div id="compareDaily">${groups
   .map(([key, label], i) => {
     const { hits, n } = replay[key];
     return `<button aria-pressed="${!i}"><span>${label}</span><b>${pct(hits, n)}</b><i><em style="width:${(100 * hits) / n}%"></em></i><small>${hits} / ${n.toLocaleString("en-US")}</small></button>`;
   })
   .join("")}</div>
 <div><div class="heading"><b id="dailyCount"></b><small>252 trading days each</small></div>
 <div class="dailyLegend"><span>Right</span><span>Wrong</span><span>No calls</span><small id="peakCalls"></small></div>
 <div class="windowBars"><svg viewBox="0 0 995 110" preserveAspectRatio="none" aria-hidden="true"></svg><input type="range" min="0" max="${last}" value="${last}" aria-label="Pick a 252-day window"></div>
 <div id="dailyRead" aria-live="polite"></div></div></div>
 <p id="dailyNote"></p><small>We could replay prices. We couldn’t check the contract at both dates for any 52.1% call.</small>`;
  const slider = box.querySelector("input")!;
  const chart = box.querySelector("svg")!;
  const choices = box.querySelectorAll("button");
  function draw(index: number) {
    const [key, label] = groups[index]!;
    choices.forEach((b, i) => b.setAttribute("aria-pressed", String(index === i)));
    const { curve, ci } = replay[key];
    const peak = Math.max(...curve.map((p) => p[1]!));
    get("peakCalls").textContent = "Peak · " + peak + " calls";
    const scale = 100 / peak;
    const count = curve.filter((p) => p[1]).length;
    get("dailyCount").textContent = count + " / " + curve.length + " windows with calls";
    const area = (k: number) =>
      "M0 108" + curve.map((p, i) => "H" + i + "V" + (108 - p[k]! * scale).toFixed(2)).join("") + "H995V108Z";
    chart.innerHTML = `<path fill="#edac77" d="${area(1)}"/><path fill="#304ac5" d="${area(0)}"/><rect id="dailyCursor" y="0" width="4" height="110" fill="#14182e"/>`;
    get("dailyNote").textContent =
      (key === "exact"
        ? "23 calls. Too few to tell. "
        : key === "lower"
          ? "Only 19 calls in this direction. "
          : key === "nearby"
            ? "All calls from 50% up to 55%, excluding 55%. "
            : "All daily calls, including low confidence. ") +
      "95% range · " +
      ci.map((x) => x.toFixed(1) + "%").join(" to ");
    slider.oninput = () => {
      const i = slider.valueAsNumber;
      const [h, k] = curve[i]!;
      const text = fmt(String(dates[i]![0])) + " – " + fmt(String(dates[i]![1]));
      const tally = k ? h + " / " + k + " right" : "No calls";
      get("dailyRead").innerHTML = `<span>${text}</span><b>${tally}</b>`;
      get("dailyCursor").setAttribute("x", String(Math.min(i, 991)));
      slider.setAttribute("aria-valuetext", label + ", " + text + ", " + tally);
    };
    slider.dispatchEvent(new Event("input"));
  }
  choices.forEach((b, i) => (b.onclick = () => draw(i)));
  draw(0);
  get("matchCoverage").textContent =
    `We could check both contract dates for ${replay.verified.n} of ${replay.all.n.toLocaleString("en-US")} calls. None showed 52.1%. Yahoo lacked most expired contracts. We can test direction, but we can’t tell which calls would have passed the live checks.`;
}
dailyReplay();
function reversalView(earlier = true) {
  const { n, base, hits, band, changed, above, originalAbove, gain } = earlier ? priorTest : reverse;
  const curve = earlier ? priorTest.curve.map((p) => p.slice(2).map(Number)) : reverse.curve;
  const dates = earlier ? priorTest.curve : checkpoint.all.curve;
  const last = curve.length - 1;
  const x = (i: number) => 4 + (392 * i) / last;
  const y = (k: number) => 8 + ((75 - (100 * k) / 252) * 150) / 35;
  const line = (col: number) =>
    curve.map((p, i) => (i ? "L" : "M") + x(i).toFixed(2) + " " + y(p[col]!).toFixed(2)).join("");
  const stat = (label: string, a: string, b: string) =>
    `<div class="pairStat"><span>${label}</span><span>${a}</span><b>${b}</b></div>`;
  const box = get("reverseView");
  box.innerHTML = `<div class="heading"><h2>50–55% reversal</h2><div class="periodChoice" role="group" aria-label="Backtest period"><button aria-pressed="${earlier}">2020–21</button><button aria-pressed="${!earlier}">2022–26</button></div></div>
 <div class="dailyGrid"><div>
 <div class="pairRate">${pct(hits, n)} <span>${Math.abs(hits - base)} ${hits < base ? "fewer" : "more"} correct forecasts</span></div>
 ${stat("Accuracy", "Original", "Reversal")}
 ${stat("2020–21", pct(priorTest.base, priorTest.n), pct(priorTest.hits, priorTest.n))}
 ${stat("2022–26", pct(reverse.base, reverse.n), pct(reverse.hits, reverse.n))}
 ${stat("Windows > 57.2%", originalAbove + " / " + curve.length, above + " / " + curve.length)}
 <p>${earlier ? "The reversal lost to the original in all 247 windows." : "We chose the range after seeing these results."}</p></div>
 <div>
 <div class="plotLegend"><span>Reversal</span><span class="allDates">Original</span><span>57.2% target</span></div>
 <div class="plotArea"><div class="ticksY"><span>75%</span><span>40%</span></div>
 <div class="trace"><svg viewBox="0 0 400 166" preserveAspectRatio="none" aria-hidden="true">
 <path d="M0 8H400 M0 158H400" stroke="#e0e3ee"/>
 <path d="M0 ${y(0.572 * 252)}H400" stroke="#b64e22" stroke-width="1.6" stroke-dasharray="5 4"/>
 <path d="${line(0)}" stroke="#8d97b2" fill="none" stroke-width="1.6" vector-effect="non-scaling-stroke"/>
 <path d="${line(1)}" stroke="#304ac5" fill="none" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
 <line id="flipLine" y1="0" y2="166" stroke="#7480ad"/><circle id="flipDot" r="4" fill="#304ac5" stroke="white"/>
 </svg><input type="range" min="0" max="${last}" value="${last}" aria-label="Compare 252-day windows"></div></div>
 <div class="plotDates"><span>${fmt(String(dates[0]![1]))}</span><span>${fmt(String(dates[last]![1]))}</span></div>
 <div class="readout" id="flipRead"></div></div></div>
 <details><summary>Test details · ${n.toLocaleString("en-US")} forecasts</summary>
 <p>We reversed ${changed} forecasts with confidence from 50% to below 55%. We got ${band} of those right and ${hits} right overall. Each window covers 252 trading days and overlaps the next by 251.</p>
 ${
   earlier
     ? Object.entries(priorTest.years)
         .map(([year, r]) => stat(year + " · " + r.n + " calls", pct(r.base, r.n), pct(r.hits, r.n)))
         .join("")
     : ""
 }
 <p>95% range for the change in accuracy · ${gain.map((v) => v.toFixed(1)).join(" to ")} percentage points.</p>
 <p>We used 2017–19 to prepare the earlier test. The later model trained on these prices. This is a historical comparison. We could replay price direction, but most expired contracts were unavailable.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-${earlier ? "before-2022" : "reverse"}.md">Test rules</a></details>`;
  const toggles = box.querySelectorAll<HTMLButtonElement>(".periodChoice button");
  toggles.forEach(
    (button, i) =>
      (button.onclick = () => {
        if (earlier === (i === 0)) return;
        reversalView(i === 0);
        box.querySelector<HTMLButtonElement>('[aria-pressed="true"]')!.focus({ preventScroll: true });
      }),
  );
  const slider = box.querySelector("input")!;
  slider.oninput = () => {
    const i = slider.valueAsNumber;
    const [a, b, c] = curve[i]!;
    const period = fmt(String(dates[i]![0])) + " – " + fmt(String(dates[i]![1]));
    const rates = "Reversal " + pct(b!, 252) + " · Original " + pct(a!, 252);
    get("flipRead").innerHTML = `<span>${period}</span><b>${rates}</b>`;
    slider.setAttribute("aria-valuetext", period + ", " + rates + ", " + c + " reversed");
    for (const key of ["x1", "x2"]) get("flipLine").setAttribute(key, String(x(i)));
    get("flipDot").setAttribute("cx", String(x(i)));
    get("flipDot").setAttribute("cy", String(y(b!)));
  };
  slider.dispatchEvent(new Event("input"));
}
reversalView();
function adaptiveView() {
  const a = switching;
  const curve = a.curve;
  const last = curve.length - 1;
  const x = (i: number) => 4 + (392 * i) / last;
  const y = (hits: number) => 8 + ((75 - (100 * hits) / 252) * 150) / 35;
  const path = (col: number) =>
    curve.map((p, i) => (i ? "L" : "M") + x(i).toFixed(2) + " " + y(Number(p[col])).toFixed(2)).join("");
  const box = get("adaptiveView");
  const rateRow = (label: string, r: (typeof a.years)["2020"]) =>
    `<div class="modelRow four"><span>${label}</span><span>${pct(r.base, r.n)}</span><span>${pct(r.fixed, r.n)}</span><span>${pct(r.adaptive, r.n)}</span><b>${pct(r.hits, r.n)}</b></div>`;
  const cols = (label: string) =>
    `<div class="modelRow four"><span>${label}</span><span>Original</span><span>Fixed</span><span>Adaptive</span><b>Switch</b></div>`;
  const counts = a.choices;
  const comparisons = a.n - counts.consensus;
  box.innerHTML = `<div class="heading"><h2>Historical accuracy</h2><small>${fmt(String(curve[0]![0]))} – ${fmt(String(curve[last]![1]))} · ${a.n.toLocaleString("en-US")} forecasts</small></div>
 <div class="dailyGrid"><div>
 <div class="pairRate">${pct(a.hits, a.n)} <span>${a.fixed - a.hits} fewer correct calls than fixed</span></div>
 <div class="pairStat"><span>Model</span><span>Accuracy</span><span>Correct / total</span></div>
 ${[
   ["Switch", a.hits],
   ["Fixed", a.fixed],
   ["Adaptive", a.adaptive],
   ["Original", a.base],
 ]
   .map(
     ([name, k]) =>
       `<div class="pairStat"><span>${name}</span><b>${pct(Number(k), a.n)}</b><span>${Number(k).toLocaleString("en-US")} / ${a.n.toLocaleString("en-US")}</span></div>`,
   )
   .join("")}
 <small>Switch beat fixed in ${a.wins} of ${curve.length.toLocaleString("en-US")} overlapping 252-session windows.</small></div>
 <div><div class="plotLegend"><span>Switch</span><span class="fixedLine">Fixed</span><span>58.8% target</span></div>
 <div class="plotArea"><div class="ticksY"><span>75%</span><span>40%</span></div>
 <div class="trace"><svg viewBox="0 0 400 166" preserveAspectRatio="none" aria-hidden="true">
 <path d="M0 8H400 M0 158H400" stroke="#e0e3ee"/>
 <path d="M0 ${y(0.588 * 252)}H400" stroke="#b64e22" stroke-width="1.6" stroke-dasharray="5 4"/>
 <path d="${path(3)}" stroke="#188276" fill="none" stroke-width="1.7" vector-effect="non-scaling-stroke"/>
 <path d="${path(5)}" stroke="#304ac5" fill="none" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
 <line id="adaptiveLine" y1="0" y2="166" stroke="#7480ad"/><circle id="adaptiveDot" r="4" fill="#304ac5" stroke="white"/>
 </svg><input type="range" min="0" max="${last}" value="${last}" aria-label="Compare switching and fixed over 252 sessions"></div></div>
 <div class="plotDates"><span>${fmt(String(curve[0]![1]))}</span><span>${fmt(String(curve[last]![1]))}</span></div>
 <div class="readout" id="adaptiveRead"></div></div></div>
 <details><summary>Which model did the agent choose?</summary>
 <p>All three agreed ${counts.consensus.toLocaleString("en-US")} times. The agent chose a model on ${comparisons} dates.</p>
 ${(["fixed", "base", "signal"] as const).map((k) => `<div class="calbar"><span>${modelNames[k]}</span><i><em style="width:${(100 * counts[k]) / comparisons}%"></em></i><b>${counts[k]}</b></div>`).join("")}
 <p>The agent scores the last 40 settled disagreements. A correct call earns two points in similar markets and one otherwise. It starts with fixed for the first 12 results. Ties favor fixed, then original.</p></details>
 <details><summary>Market conditions and annual results</summary>
 ${cols("Trend · Risk")}${Object.entries(a.states)
   .map(([key, r]) => rateRow(marketLabel(key), r))
   .join("")}
 ${cols("Year")}${Object.entries(a.years)
   .map(([year, r]) => rateRow(year, r))
   .join("")}</details>
 <details><summary>How we tested it</summary>
 <p>Backtest frozen · Outcomes through 28 Dec 2026. Live results stay separate. Accuracy measures direction only.</p>
 <p>Switch beat the 58.8% target in ${a.above[3]} windows. Against fixed in the same windows, it won ${a.wins}, tied ${a.ties} and lost ${curve.length - a.wins - a.ties}.</p>
 <p>Fixed reverses forecasts from 50% to below 55% confidence. Adaptive reverses only after enough errors in similar markets. We match the 21-day trend and volatility.</p>
 <p>Switching changed ${a.changed} fixed calls. It corrected ${a.corrected} and lost ${a.changed - a.corrected}. The 95% range for the gain was ${a.gain.map((v) => v.toFixed(1)).join(" to ")} percentage points.</p>
 <p>We used results known by each close. The price archive may include revisions. We had already seen these years, so live results matter.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-selector.md">Test rules</a></details>`;
  const slider = box.querySelector("input")!;
  slider.oninput = () => {
    const i = slider.valueAsNumber;
    const p = curve[i]!;
    const period = fmt(String(p[0])) + " – " + fmt(String(p[1]));
    const rates = "Switch " + pct(Number(p[5]), 252) + " · Fixed " + pct(Number(p[3]), 252);
    get("adaptiveRead").innerHTML = `<span>${period}</span><b>${rates}</b>`;
    slider.setAttribute("aria-valuetext", period + ", " + rates);
    for (const k of ["x1", "x2"]) get("adaptiveLine").setAttribute(k, String(x(i)));
    get("adaptiveDot").setAttribute("cx", String(x(i)));
    get("adaptiveDot").setAttribute("cy", String(y(Number(p[5]))));
  };
  slider.dispatchEvent(new Event("input"));
}
function marketLabel(state: string) {
  return (
    (state.startsWith("positive") ? "Up" : "Flat/down") +
    " · " +
    (state.endsWith("elevated") ? "High" : "Normal")
  );
}
adaptiveView();

function gateView() {
  const { base, n, signal, changed, disagreements, years } = gate;
  const eligible = Object.values(years).reduce((sum, r) => sum + r.n, 0);
  get("gateChart").innerHTML = `<div class="heading"><h2>Override threshold</h2><small>2022–26</small></div>
 <div class="bound labels"><span>Year</span><span>Peak lower bound</span><b>50%</b></div>
 ${Object.entries(years)
   .map(
     ([year, r]) =>
       `<div class="bound"><span>${year}</span><div class="threshold" aria-hidden="true"><i style="width:${pct(r.peak ?? 0, 0.5)}"></i></div><b>${r.peak === null ? "—" : pct(r.peak, 1)}</b></div>`,
   )
   .join("")}
 <small>Highest eligible 95% lower bound per year. No eligible comparisons in 2022.</small>
 <div class="scoreline"><span>Disagreements <b>${disagreements}</b></span><span>Eligible <b>${eligible}</b></span><span>Overrides <b>${changed}</b></span></div>`;
  get("gateResult").innerHTML = `<div class="meta">Conditional model · 7 trading sessions</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>Identical to the price benchmark</h2>
 <div class="meta">Gas data never changed the call.</div>
 <div class="gain"><div class="heading"><span>Price benchmark</span><b>${pct(base, n)}</b></div><div class="heading"><span>Accuracy difference</span><b>${delta(signal - base, n)} pp</b></div></div>
 `;
}
gateView();

function gateLedger(log: Log) {
  const box = get("gateLedger");
  const calls = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, c]) => {
      const v = c.signals.confidence;
      return v ? [{ day, v, result: log.scores[day]?.["7"] }] : [];
    });
  const latest = calls[0];
  const done = calls.filter((c) => c.result);
  const count = done.length;
  const wins = done.filter((c) => c.result!.actual === c.v.signal).length;
  const base = done.filter((c) => c.result!.actual === c.v.base).length;
  const changes = done.filter((c) => c.v.switched);
  const fixed = changes.filter((c) => c.result!.actual === c.v.signal).length;
  const progress = calls.slice(-252).filter((c) => c.result).length;
  const test = log.forwardTest;
  const blocked = log.overrideBlocked === log.close;
  const verdict = !test
    ? "TBA"
    : test.changed === 0
      ? "No switches yet"
      : test.gainCI[0]! > 0
        ? "Evidence of improvement"
        : test.gainCI[1]! < 0
          ? "Evidence of underperformance"
          : "Inconclusive";
  const direction = (b: boolean) => (b ? "Higher" : "Unchanged or lower");
  box.innerHTML = `<div class="heading"><h2>Seven-session forecast</h2><small>${latest ? "Issued " + fmt(latest.v.issued) + " · " + latest.v.issued.slice(11, 16) + " UTC" : log.close ? "Reference close · " + fmt(log.close) : ""}</small></div>
 ${blocked ? "<p>The starting price changed. We skipped the call.</p>" : ""}
 ${
   latest
     ? `<div class="scoreline"><span>Reference close <b>${fmt(latest.day)}</b></span><span>Selected model <b>${latest.v.switched ? "Fundamentals" : "Price"}</b></span><span>Forecast <b>${direction(latest.v.signal)}</b></span></div>
 <small>${latest.v.physical === null ? "Fundamental data unavailable" : latest.v.physical === latest.v.base ? "Models agree" : `Fundamentals won ${latest.v.wins} of ${latest.v.n} prior disagreements · Lower bound ${latest.v.n ? pct(latest.v.lower, 1) : "—"}`}</small>`
     : blocked
       ? ""
       : "<p>Forecast · TBA</p>"
 }
 <div class="heading picks"><h2>Do overrides improve accuracy?</h2><small>${progress} / 252 settled</small></div>
 <progress aria-label="Forward evaluation" max="252" value="${progress}"></progress>
 <div class="heading"><b>${verdict}</b><small>${changes.length} settled overrides</small></div>
 ${test ? `<p>First 252 forecasts · ${pct(test.signal, test.n)} accuracy · ${delta(test.signal - test.base, test.n)} pp relative to price · 95% interval ${test.gainCI.map((v) => v.toFixed(1)).join(" to ")} pp. ${test.passes ? "Both criteria met." : "Both criteria required for validation."}</p>` : ""}
 <div class="scoreline"><span>Conditional <b>${count ? pct(wins, count) : "—"}</b></span><span>Price benchmark <b>${count ? pct(base, count) : "—"}</b></span><span>Difference <b>${count ? delta(wins - base, count) + " pp" : "—"}</b></span></div>
 <details><summary>Evaluation criteria</summary>
 <p>We check the seventh close. Flat counts as down.</p>
 <p>After 252 results, we check two things. Did accuracy beat 57.2%? Did the full 95% range for the gain stay above zero?</p>
 <p>All settled overrides · ${fixed} errors corrected, ${changes.length - fixed} introduced.</p></details>
 ${
   calls.length
     ? `<div class="logrow labels"><span>Close</span><span>Forecast</span><span>Actual</span><span>Result</span></div>
 ${calls
   .slice(0, 20)
   .map(
     ({ day, v, result }) =>
       `<div class="logrow"><span>${fmt(day)}<small>${v.switched ? "Fundamentals" : "Price"}</small></span><span>${dir(v.signal)}</span><span>${result ? dir(result.actual) : "—"}<small>${result ? fmt(result.end) : ""}</small></span>${!result ? legacyStatus(log, day) : result.actual === v.signal ? '<b class="pos">Correct</b>' : '<b class="neg">Incorrect</b>'}</div>`,
   )
   .join("")}`
     : ""
 }
 <small><a href="/data/gaspulse.json">Forecast log</a></small>`;
}

const direction = (v: boolean) => (v ? "Higher" : "Unchanged or lower");
function utcStamp(stamp?: string) {
  return stamp ? fmt(stamp) + " · " + stamp.slice(11, 16) + " UTC" : "TBA";
}
function refreshLabel(log: Log) {
  const stamp = lastRefresh(log);
  const state = error
    ? "Saved copy"
    : log.failed
      ? "Check failed"
      : overdue(log, Date.now())
        ? "Refresh overdue"
        : "TTF feed";
  return state + " · Last success " + utcStamp(stamp);
}
function expectedCheck(row: Matched) {
  const when = new Date(row.target + "T03:17:00Z");
  when.setUTCDate(when.getUTCDate() + 1);
  if (Date.now() > when.getTime()) return "Awaiting verified price";
  return "Est. check · " + fmt(when.toISOString()) + " · 03:17 UTC";
}
function outcome(row: Matched) {
  return row.suspended
    ? "Suspended"
    : row.result
      ? row.signal === row.result.actual
        ? "Correct"
        : "Incorrect"
      : row.progress === 7
        ? "Settlement · TBA"
        : 7 - row.progress + " trading " + (row.progress === 6 ? "close" : "closes") + " left";
}
function banner() {
  const box = get("forecastBanner");
  box.hidden = !(research || forward);
  const trial = get("trial252");
  trial.hidden = box.hidden;
  if (!trial.hidden) {
    const step = trial.querySelector<HTMLButtonElement>('[data-step][aria-pressed="true"]')?.dataset.step;
    const wasOpen = trial.querySelector("details")?.open;
    trial.innerHTML = trialView(live ?? undefined, error, fmt);
    bindCheckpoints(trial, step);
    if (wasOpen) trial.querySelector("details")?.setAttribute("open", "");
  }
  if (!live) {
    box.textContent = error ? "Live prices unavailable. Retry below." : "Checking the latest forecast…";
    return;
  }
  if (box.hidden) return;
  const latest = Object.entries(live.matched ?? {}).sort(([a], [b]) => b.localeCompare(a))[0];
  box.classList.toggle("contract", !!latest);
  if (latest) {
    const [origin, r] = latest;
    const alt = live.selector?.[origin];
    const label = r.suspended
      ? "Suspended"
      : r.result
        ? "Scored"
        : live.failed || error || overdue(live, Date.now())
          ? "Last recorded"
          : origin !== live.close
            ? "Previous"
            : "Daily";
    const steps = Array.from(
      { length: 7 },
      (_, i) => `<i class="${i < r.progress ? "filled" : ""}"></i>`,
    ).join("");
    const verdict = alt && r.result ? (alt.signal === r.result.actual ? "Correct" : "Incorrect") : "TBA";
    box.innerHTML = `<div><span>${label} TTF · Switch</span><b>${alt ? direction(alt.signal) : "TBA"}</b><span>${alt ? fmt(alt.issued) + " · " + alt.issued.slice(11, 16) + " UTC" : "No paired call"}</span></div>
    <div><span>Model selected</span><b>${alt ? modelNames[alt.choice] : "TBA"}</b><span>${pct(r.confidence, 1)} original estimate</span></div>
 <div><span>${r.result ? "Closed " + fmt(r.result.end) : outcome(r)}</span><div class="sessions" aria-hidden="true">${steps}</div>
 <strong>Result · ${r.suspended ? "Suspended" : verdict}</strong>
 <span>${r.suspended ? "Reference price revised" : r.result ? "Scored " + fmt(r.result.checked) : expectedCheck(r)}</span></div>`;
    return;
  }
  const day = live.close;
  const current = live.calls[day]?.signals;
  const decision = current?.accuracy;
  const challenge = current?.calibration;
  const reference = current?.agent?.votes.return21;
  const suspended = live.progress7?.[day] === null;
  const active = decision?.signal != null && !suspended;
  const archived = suspended && reference !== undefined;
  const label = archived ? "Archived price forecast" : active ? "TTF forecast" : "TTF decision";
  const title = archived
    ? direction(reference)
    : active
      ? direction(decision!.signal!)
      : decision && !suspended
        ? "Abstained"
        : "Forecast · TBA";
  const status = suspended
    ? "Reference price revised · Excluded from scoring"
    : !decision
      ? "Forecast · TBA"
      : !active
        ? decision.n < 30
          ? "Fewer than 30 matches"
          : "Raw accuracy below 60%"
        : challenge?.probability != null
          ? "Calibrated confidence · " + pct(challenge.probability, 1)
          : "Raw confidence · " + pct(decision.estimate, 1);
  const timestamp = archived ? current?.agent?.issued : decision?.issued;
  box.innerHTML = `<div><span>${label} · 7 sessions</span><b>${title}</b></div><div><span>Close · ${fmt(day)}${timestamp ? " · Logged " + fmt(timestamp) + " " + timestamp.slice(11, 16) + " UTC" : ""}</span><strong>${status}</strong></div>`;
}
function accuracyLedger(log: Log) {
  const current = log.calls[log.close]?.signals;
  const decision = current?.accuracy;
  const challenge = current?.calibration;
  const records = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, c]) => {
      const v = c.signals.accuracy;
      return v ? [{ day, v, result: log.scores[day]?.["7"], progress: log.progress7?.[day] }] : [];
    });
  const issued = records.filter((r) => r.v.signal !== null);
  const done = issued.filter((r) => r.result);
  const correct = done.filter((r) => r.v.signal === r.result!.actual).length;
  const paired = done.filter((r) => log.calls[r.day]!.signals.calibration?.probability != null);
  const wins = paired.filter(
    (r) => log.calls[r.day]!.signals.calibration!.signal === r.result!.actual,
  ).length;
  const brier = (adjusted: boolean) =>
    paired.length
      ? (
          paired.reduce(
            (total, r) =>
              total +
              ((adjusted ? log.calls[r.day]!.signals.calibration!.probability! : r.v.estimate) -
                Number(r.v.signal === r.result!.actual)) **
                2,
            0,
          ) / paired.length
        ).toFixed(4)
      : "—";
  const daily = Object.entries(log.matched ?? {}).sort(([a], [b]) => b.localeCompare(a));
  const summary = liveSummary(log);
  const oldest = daily.filter(([, r]) => !r.suspended && !r.result).at(-1);
  const rate = (model: keyof typeof summary.correct) =>
    summary.count ? pct(summary.correct[model], summary.count) : "TBA";
  const [latest, today] = daily[0] ?? [];
  const choice = latest ? log.selector?.[latest] : undefined;
  const dailyTable = today
    ? `<div class="heading"><h2>Direction · All dates</h2><small>${summary.count} scored · ${summary.waiting} pending${summary.suspended ? " · " + summary.suspended + " suspended" : ""}${summary.unpaired ? " · " + summary.unpaired + " incomplete" : ""}</small></div>
 <div class="modelRow four"><span>Reference</span><span>Original</span><span>Fixed</span><span>Adaptive</span><b>Switch</b></div>
 <div class="modelRow four"><span>Accuracy</span><span>${rate("original")}</span><span>${rate("reverse")}</span><span>${rate("adaptive")}</span><b>${rate("selector")}</b></div>
 ${daily
   .slice(0, 10)
   .map(([day, r]) => {
     const cell = (signal: boolean | undefined) =>
       signal === undefined
         ? "No pair"
         : (signal ? "Higher" : "Flat/down") +
           `<small>${r.suspended ? "Suspended" : r.result && r.progress === 7 ? (signal === r.result.actual ? "Correct" : "Incorrect") : "TBA"}</small>`;
     return `<div class="modelRow four"><span>${fmt(day)}<small>${r.result ? (r.result.actual ? "Higher" : "Flat/down") : pct(r.confidence, 1) + " conf."}</small></span><span>${cell(r.signal)}</span><span>${cell(log.reverse?.[day]?.signal)}</span><span>${cell(log.adaptive?.[day]?.signal)}</span><b>${cell(log.selector?.[day]?.signal)}</b></div>`;
   })
   .join("")}
 ${choice ? `<div class="modelRow four"><span>Latest points</span><span>${choice.scores.base}</span><span>${choice.scores.fixed}</span><span>${choice.scores.signal}</span><b>${modelNames[choice.choice]}</b></div>` : ""}
 ${oldest && oldest[0] !== latest ? `<small>Oldest pending · ${fmt(oldest[0])} · ${expectedCheck(oldest[1])}</small>` : ""}
 <small>Accuracy updates after seven closes and a contract match. Only dates with all four forecasts count.</small>
 <details><summary>When do the numbers update?</summary>
 <p>Latest TTF close · ${fmt(log.close)}<br>Last check · ${utcStamp(log.checked)}<br>Last successful refresh · ${utcStamp(lastRefresh(log))}<br>Next scheduled check · ${utcStamp(nextPriceCheck(Date.now()))}<br>Last scored result · ${utcStamp(summary.latest)}</p>
 <p>Price checks run at 03:17, 09:17, 15:17 and 21:17 UTC. The daily forecast runs at 09:17 UTC after a close. Data and schedules can slip. The backtest stays fixed.</p></details>
 ${log.matchedFailed || log.adaptiveFailed || log.selectorFailed ? "<small>Forecast check unavailable</small>" : ""}
 <details><summary>Forecast rules</summary><p>Original estimate · ${today.hits} of ${today.n} similar calls were right. We add 10 hits and 10 misses to reduce overconfidence. The estimate applies to the original model only.</p><p>Fixed reverses all calls from 50% to below 55% confidence. Adaptive reverses only if at least 60% of the last 40 comparable calls missed, with at least 12 results. Switch scores the last 40 settled disagreements. A correct call earns two points in similar markets and one otherwise. Ties favor fixed, then original. The result date depends on price availability.</p>
 <p>Yahoo Finance · NYMEX TTF · <a href="/data/gaspulse.json">Full log</a></p></details>`
    : "<p>Daily forecast · TBA</p>";
  get("selectLive").innerHTML =
    `${dailyTable}${decision?.signal != null && challenge?.signal != null ? `<p>Raw confidence · ${pct(decision.estimate, 1)} &nbsp; Challenger · ${direction(challenge.signal)} (${pct(challenge.confidence!, 1)})</p>` : ""}
${
  records.length
    ? `<div class="heading picks"><h2>Selective model</h2><small>${done.length} settled · ${records.length - issued.length} abstentions</small></div>
 ${log.progress7?.[log.close] === null ? "<small>The first price changed. We excluded that call.</small>" : decision?.signal != null ? `<p>Selective forecast · ${direction(decision.signal)}</p>` : ""}${
   records.length
     ? `<div class="scoreline"><span>Issued <b>${issued.length}</b></span><span>Coverage <b>${records.length ? pct(issued.length, records.length) : "—"}</b></span><span>Correct <b>${done.length ? correct + " / " + done.length : "—"}</b></span><span>Accuracy <b>${done.length ? pct(correct, done.length) : "—"}</b></span></div>
 ${
   records.length
     ? `<div class="logrow labels"><span>Close</span><span>Forecast</span><span>Actual</span><span>Result</span></div>
 ${records
   .slice(0, 20)
   .map(
     ({ day, v, result, progress }) =>
       `<div class="logrow"><span>${fmt(day)}</span><span>${v.signal === null ? "Abstained" : dir(v.signal)}</span><span>${result ? dir(result.actual) : "—"}</span>${v.signal === null ? "Unscored" : result ? (result.actual === v.signal ? '<b class="pos">Correct</b>' : '<b class="neg">Incorrect</b>') : progress === null ? "Suspended" : `<span>TBA<small>${progress ?? 0} / 7 closes</small></span>`}</div>`,
   )
   .join("")}`
     : ""
 }
 <div class="heading"><b>Calibration test</b><small>${paired.length} paired results</small></div>
 <div class="heading"><small>Brier score · Raw / calibrated</small><b>${brier(false)} / ${brier(true)}</b></div>
 <div class="heading"><small>Challenger accuracy</small><b>${paired.length ? pct(wins, paired.length) : "—"}</b></div>
`
     : ""
 }`
    : ""
}`;
}

function ledger() {
  get("legacyNote").textContent =
    forward && live?.blocked
      ? `Legacy forecasts · ${live.blocked} suspended date${live.blocked === 1 ? "" : "s"} after a price revision.`
      : "";
  const box = get("ledger");
  box.hidden = !forward;
  if (!forward || !live) return;
  const log = live;
  accuracyLedger(log);
  gateLedger(log);
  regimeLedger(log);
  hybridLedger(log);
  discoveryLedger(log, "physical");
  discoveryLedger(log, "discovery");
  const calls = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, entry]) => {
      const a = entry.signals.agent;
      if (!a) return [];
      return [{ day, a, actual: log.scores[day]?.["7"], pred: a.calls["7"].signal }];
    });
  const done = calls.filter((c) => c.actual);
  const rate = (count: number) => (done.length ? pct(count, done.length) : "—");
  const hits = done.filter((c) => c.pred === c.actual!.actual).length;
  const mark = (pred: boolean, actual?: boolean) =>
    actual === undefined
      ? "<span>TBA</span>"
      : pred === actual
        ? '<b class="pos">Correct</b>'
        : '<b class="neg">Incorrect</b>';
  box.innerHTML = `
 <div class="heading"><h2>Adaptive model · 7 sessions</h2><small>${done.length} scored · ${unresolved(log, calls, calls.length - done.length)}</small></div>
 <div class="scoreline"><span>Model <b>${rate(hits)}</b></span><span>≤ 0% <b>${rate(done.filter((c) => !c.actual!.actual).length)}</b></span><span>2022–26 benchmark <b>54.0%</b></span></div>
 ${
   calls.length
     ? `<div class="logrow labels"><span>Close</span><span>Forecast</span><span>Actual</span><span>Result</span></div>
 ${calls
   .slice(0, 20)
   .map(
     ({ day, a, actual, pred }) =>
       `<div class="logrow"><span>${fmt(day)}<small>${names[a.choice]}</small></span><span>${dir(pred)}<small>Issued ${fmt(a.issued)} · ${a.issued.slice(11, 16)} UTC</small></span><span>${actual ? dir(actual.actual) : "—"}<small>${actual ? fmt(actual.end) : ""}</small></span>${actual ? mark(pred, actual.actual) : legacyStatus(log, day)}</div>`,
   )
   .join("")}`
     : "Forecast · TBA"
 }
 <details><summary>Six signals · live scores</summary><div class="logrow labels"><span>Signal</span><span>Latest forecast</span><span>Accuracy</span><span>Correct</span></div>${options
   .slice(1)
   .map(
     (k) =>
       `<div class="logrow"><span>${names[k]}</span><span>${calls[0] ? dir(calls[0].a.votes[k]) : "—"}</span><span>${rate(done.filter((c) => c.a.votes[k] === c.actual!.actual).length)}</span><span>${done.filter((c) => c.a.votes[k] === c.actual!.actual).length} / ${done.length}</span></div>`,
   )
   .join("")}</details>
 <small>Scored after seven trading closes · <a href="/data/gaspulse.json">Full log</a></small>`;
}

function render() {
  banner();
  get("research").hidden = !research;
  const legacy = document.querySelector<HTMLDetailsElement>(".legacy")!;
  if (legacy.dataset.mode !== String(forward)) {
    legacy.open = !forward;
    legacy.dataset.mode = String(forward);
    legacy.querySelector("summary")!.hidden = !forward;
  }
  get("liveArchive").hidden =
    get("selectLive").hidden =
    get("gateLive").hidden =
    get("regimeLive").hidden =
    get("combinedLive").hidden =
    get("physicalLive").hidden =
    get("priceLive").hidden =
      !forward || !live;
  ledger();
  get("allBooks").hidden = get("paperLive").hidden = !forward;
  if (forward) {
    const el = get("paperLive");
    const expanded = Array.from(el.querySelectorAll("details"), (d) => d.open);
    el.innerHTML = livePaper(live?.paper, !!live?.paperFailed, fmt);
    el.querySelectorAll("details").forEach((d, i) => (d.open = expanded[i] ?? false));
  }

  get("five").hidden = !five;
  get("standard").hidden = five || research;
  document.querySelector("h1")!.textContent = research
    ? "TTF direction"
    : five
      ? "Five years of calls"
      : forward
        ? "Live forecasts"
        : "Five signals vs seasonality";
  document.querySelector(".kicker")!.textContent =
    five || research ? "Dutch TTF futures · 7 sessions" : "Dutch TTF futures";

  buttons.forEach((b, i) =>
    b.setAttribute("aria-pressed", String(i === (research ? 0 : five ? 1 : forward ? 3 : 2))),
  );
  get("metric").textContent = forward ? "Five physical signals" : "Correct direction";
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
        : overdue(live, Date.now())
          ? "Check overdue"
          : live.missing.length
            ? "Missing " + live.missing.map((k) => signals[k as Single][0]).join(", ")
            : "";
  get("status").textContent = forward
    ? problem ||
      (live?.calibrationFailed ? "Calibration unavailable" : "") ||
      (live?.accuracyFailed ? "Selective forecast unavailable" : "") ||
      (live?.confidenceFailed ? "Conditional forecast unavailable" : "") ||
      (live?.regimeFailed && live?.overrideBlocked !== live?.close ? "Regime forecast unavailable" : "") ||
      (live?.hybridFailed ? "Combined forecast unavailable" : "") ||
      (live?.physicalFailed ? "Fundamentals update unavailable" : "") ||
      (live?.agentFailed ? "Agent check failed" : "")
    : "";
  get("checked").textContent = live ? refreshLabel(live) : problem;
  get("rows").innerHTML =
    `<div class="row labels"><span>Sessions</span><span>Seasonal</span><span>All five</span><span>${forward ? "Result" : "Gain (pp)"}</span></div>
 ${horizons
   .map((t) => {
     const { base, signal, n } = counts("all", t);
     const f = forecast("all", t),
       result = live?.scores[live.close]?.[t];
     const stat = (v: number) => `<span>${pct(v, n)}<i><b style="width:${pct(v, n)}"></b></i></span>`;
     return `<button class="row" data-t="${t}" aria-label="${session(t)} · seasonal ${forward ? (f ? dir(f.base) : "unavailable") : pct(base, n)} · all five ${forward ? (f ? dir(f.signal) : "unavailable") : pct(signal, n)} · ${forward ? (result ? dir(result.actual) : live ? legacyStatus(live, live.close) : "TBA") : delta(signal - base, n) + " percentage points"}"><strong>${t}</strong>${forward ? `<span>${f ? dir(f.base) : "—"}</span><span>${f ? dir(f.signal) : "—"}</span><span>${f ? (result ? dir(result.actual) : live ? legacyStatus(live, live.close) : "TBA") : "—"}</span>` : `${stat(base)}${stat(signal)}<span class="${signal > base ? "pos" : "neg"}">${delta(signal - base, n)}</span>`}</button>`;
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
    : "Accuracy difference in percentage points.";
  detail();
  singles();
}
buttons.forEach(
  (b, i) =>
    (b.onclick = () => {
      research = i === 0;
      five = i === 1;
      forward = i === 3;
      window.history.replaceState(
        null,
        "",
        research ? "#agent" : five ? "#five" : forward ? "#live" : "#test",
      );
      render();
    }),
);
window.addEventListener("hashchange", () => {
  const hash = location.hash;
  const tab = ["#live", "#accuracy"].includes(hash) ? 3 : hash === "#five" ? 1 : hash === "#test" ? 2 : 0;
  buttons[tab]!.click();
});
get("retry").onclick = () => void check();
async function check() {
  try {
    const r = await fetch("/data/gaspulse.json", { cache: "no-store", signal: AbortSignal.timeout(12000) });
    if (!r.ok) throw Error();
    const next = (await r.json()) as Log;
    if (
      !next?.calls ||
      !next.scores ||
      !next.close ||
      !Array.isArray(next.missing) ||
      !Number.isFinite(Date.parse(next.checked))
    )
      throw Error();
    if (Date.parse(next.checked) < Date.parse(live?.checked ?? snapshot.checked)) throw Error("Stale feed");
    for (const [day, row] of Object.entries(next.matched ?? {})) {
      if (row.result && !validResult(day, row)) throw Error("Invalid settlement");
    }
    live = next;
    error = false;
  } catch {
    error = true;
    live ??= snapshot as unknown as Log;
  }
  get("retry").hidden = !error;
  banner();
  if (forward) render();
  else get("checked").textContent = refreshLabel(live!);
}
get("paperStudy").innerHTML = researchPaper();
render();
void check();
setInterval(() => {
  if (!document.hidden) void check();
}, 300000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) void check();
});
