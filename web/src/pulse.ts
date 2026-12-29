import "@fontsource-variable/encode-sans/standard.css";
import "./pulse.css";
import discovery from "../data/discovery.json";
import agent from "../data/agent.json";
import history from "../data/gaspulse.json";
const keys = ["light", "heat", "lng", "wind", "pipe"] as const;
const horizons = ["1", "3", "7", "14"] as const;
type Single = (typeof keys)[number];
type Key = Single | "all";
type H = (typeof horizons)[number];
type Forecast = { issued: string; calls: Record<H, { signal: boolean; base: boolean }> };
type Log = {
  agentFailed?: boolean;
  failed: boolean;
  blocked: number;
  checked: string;
  missing: Key[];
  close: string;
  calls: Record<
    string,
    {
      signals: Partial<Record<Key, Forecast>> & {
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
import seven from "../data/seven.json";
let five = location.hash === "#five";
const { full, original, early } = seven;
function fiveYears() {
  const { n, signal, base, up, gainCI } = full;
  const range = (ci: number[]) => ci.map((v) => v.toFixed(1)).join(" to ");
  const marker = (v: number) => 50 + v * 5;
  get("annual").innerHTML = `
 <div class="heading"><h2>Direction accuracy</h2><small>7 trading sessions</small></div>
 <div class="annual labels"><span>Year</span><span>Seasonal</span><span aria-hidden="true">50%</span><span>All five</span><span>Calls</span></div>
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
 <h2>No clear edge</h2>
 <div>${signal - base} more correct than seasonality. The difference could be luck.</div>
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
  flat: "Flat / down",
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
 <div class="heading"><h2>Individual signals</h2><small>2022–26 · 1,051 calls</small></div>
 <div class="expert labels"><span>Signal</span><span class="ticks"><span>50%</span><b>54%</b><span>60%</span></span><span>Correct</span></div>
 ${options
   .filter((k) => k !== "flat")
   .map(
     (k) =>
       `<div class="expert"><span>${names[k]}</span><div class="bar" aria-hidden="true"><i style="width:${scale(hits[k])}"></i></div><b>${pct(hits[k], n)}</b></div>`,
   )
   .join("")}
 <small>Dashed line · always flat or down</small>`;
  get("decision").innerHTML = `<div class="meta">Agent accuracy · 7 sessions</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>${agent.passes ? "Cleared both tests" : "Below the benchmark"}</h2>
 <div>${base} correct by always calling flat or down (${pct(base, n)}).</div>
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
    `<div class="heading"><h2>Direction accuracy</h2><small>2022–26 · 7 sessions</small></div>
 <div class="annual labels"><span>Year</span><span>Return</span><span>Gap (pp)</span><span>Agent</span><span>Calls</span></div>
 ${Object.entries(years)
   .map(([y, r]) => {
     const gap = (100 * (r.signal - r.base)) / r.n;
     return `<div class="annual"><b>${y}</b><span>${pct(r.base, r.n)}</span><div class="diff ${gap < 0 ? "loss" : ""}" title="${delta(r.signal - r.base, r.n)} points"><i style="width:${Math.abs(gap) * 2}%"></i></div><b>${pct(r.signal, r.n)}</b><span>${r.n}</span></div>`;
   })
   .join("")}
 <div class="annual sum"><b>All</b><b>${pct(base, n)}</b><span>${delta(signal - base, n)}</span><b>${pct(signal, n)}</b><b>${n.toLocaleString("en-US")}</b></div>
 <small>Return = 21-session model · Gap in percentage points</small>`;
  get("searchResult").innerHTML = `<div class="meta">Discovery agent · majority vote</div>
 <div class="value"><strong>${pct(signal, n)}</strong><span>${signal} / ${n.toLocaleString("en-US")} correct</span></div>
 <h2>${base - signal} fewer correct calls</h2>
 <div class="meta">120 formulas · 3 selected monthly</div>
 <div class="gain"><b>${delta(signal - base, n)} percentage points</b>
 <div class="track" aria-hidden="true"><i style="left:${50 + gainCI[0]! * 2.5}%;width:${(gainCI[1]! - gainCI[0]!) * 2.5}%"></i><em style="left:${50 + (250 * (signal - base)) / n}%"></em></div>
 <div class="axis"><span>−20</span><span>0</span><span>+20</span></div>
 <div class="meta">95% interval &nbsp; ${gainCI.map((v) => v.toFixed(1)).join(" to ")} points</div></div>
 <button id="openLive">See live votes</button>`;
  get("openLive").onclick = () => buttons[3]!.click();
}
discoveryView();

function discoveryLedger(log: Log) {
  const box = get("discoveryLedger");
  const calls = Object.entries(log.calls)
    .sort(([a], [b]) => b.localeCompare(a))
    .flatMap(([day, entry]) => {
      const v = entry.signals.discovery;
      return v ? [{ day, v, actual: log.scores[day]?.["7"] }] : [];
    });
  const latest = calls[0];
  if (!latest) {
    box.textContent = "No discovery calls yet.";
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
    const safe = key.replace(/[^A-Za-z0-9 ]/g, "");
    return `<div class="formula"><span>${safe}</span><b>${call === undefined ? "—" : dir(call)}</b><span>${scored.length ? hits + " / " + scored.length : "—"}</span><span>${scored.length ? pct(hits, scored.length) : "—"}</span></div>`;
  };
  const older = all.filter((k) => !Object.hasOwn(latest.v.votes, k));
  const header =
    '<div class="formula labels"><span>Signal</span><span>Vote</span><span>Right</span><span>Accuracy</span></div>';
  box.innerHTML = `<div class="heading"><h2>Discovery · 7 sessions</h2><small>${done.length} scored · ${calls.length - done.length} pending</small></div>
 <div class="scoreline"><span>Agent <b>${rate("signal")}</b></span><span>21-session return <b>${rate("base")}</b></span><span>Latest call <b>${dir(latest.v.signal)}</b></span></div>
 <div class="logrow labels"><span>Close</span><span>Agent</span><span>Actual</span><span>Result</span></div>
 ${calls
   .slice(0, 20)
   .map(
     ({ day, v, actual }) =>
       `<div class="logrow"><span>${fmt(day)}</span><span>${dir(v.signal)}<small>21-session model · ${dir(v.base)}</small></span><span>${actual ? dir(actual.actual) : "—"}<small>${actual ? fmt(actual.end) : ""}</small></span>${!actual ? "Pending" : v.signal === actual.actual ? '<b class="pos">Right</b>' : '<b class="neg">Wrong</b>'}</div>`,
   )
   .join("")}
 <div class="heading picks"><h2>Latest votes</h2><small>Close · ${fmt(latest.day)}</small></div>
 ${header}${Object.keys(latest.v.votes).map(row).join("")}
 <small>Selected ${fmt(latest.v.searched)} · Locked ${fmt(latest.v.issued)} at ${latest.v.issued.slice(11, 16)} UTC</small>
 ${older.length ? `<details><summary>Past selections</summary>${header}${older.map(row).join("")}</details>` : ""}
 <details><summary>How to read the votes</summary><p>A rule votes up when the comparison holds. Otherwise it votes flat or down. Two votes decide. Each signal’s accuracy counts only its settled live calls.</p><p>Drift measures average daily log return. Breadth counts the share of rising days. Volatility measures return swings. Efficiency divides net log price change by total absolute movement.</p><a href="/data/gaspulse.json">All calls</a></details>`;
}

function ledger() {
  const box = get("ledger");
  box.hidden = !forward;
  if (!forward || !live) return;
  const log = live;
  discoveryLedger(log);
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
      ? "<span>Pending</span>"
      : pred === actual
        ? '<b class="pos">Right</b>'
        : '<b class="neg">Wrong</b>';
  box.innerHTML = `
 <div class="heading"><h2>Original agent · 7 sessions</h2><small>${done.length} scored · ${calls.length - done.length} pending</small></div>
 <div class="scoreline"><span>Agent <b>${rate(hits)}</b></span><span>Flat / down <b>${rate(done.filter((c) => !c.actual!.actual).length)}</b></span><span>2022–26 benchmark <b>54.0%</b></span></div>
 ${
   calls.length
     ? `<div class="logrow labels"><span>Close</span><span>Forecast</span><span>Actual</span><span>Result</span></div>
 ${calls
   .slice(0, 20)
   .map(
     ({ day, a, actual, pred }) =>
       `<div class="logrow"><span>${fmt(day)}<small>${names[a.choice]}</small></span><span>${dir(pred)}<small>Locked ${fmt(a.issued)} · ${a.issued.slice(11, 16)} UTC</small></span><span>${actual ? dir(actual.actual) : "—"}<small>${actual ? fmt(actual.end) : ""}</small></span>${mark(pred, actual?.actual)}</div>`,
   )
   .join("")}`
     : "No agent calls yet."
 }
 <details><summary>Six signals · live scores</summary><div class="logrow labels"><span>Signal</span><span>Latest call</span><span>Accuracy</span><span>Right</span></div>${options
   .slice(1)
   .map(
     (k) =>
       `<div class="logrow"><span>${names[k]}</span><span>${calls[0] ? dir(calls[0].a.votes[k]) : "—"}</span><span>${rate(done.filter((c) => c.a.votes[k] === c.actual!.actual).length)}</span><span>${done.filter((c) => c.a.votes[k] === c.actual!.actual).length} / ${done.length}</span></div>`,
   )
   .join("")}</details>
 <small>Scored after seven trading closes · <a href="/data/gaspulse.json">Full log</a></small>`;
}

function render() {
  get("research").hidden = !research;
  const legacy = document.querySelector<HTMLDetailsElement>(".legacy")!;
  if (legacy.dataset.mode !== String(forward)) {
    legacy.open = !forward;
    legacy.dataset.mode = String(forward);
    legacy.querySelector("summary")!.hidden = !forward;
  }
  get("discoveryLedger").hidden = !forward || !live;
  ledger();

  get("five").hidden = !five;
  get("standard").hidden = five || research;
  document.querySelector("h1")!.textContent = research
    ? "Can new signals beat 57.2%?"
    : five
      ? "Does 52.4% hold up?"
      : forward
        ? "Live forecasts"
        : "Five signals vs seasonality";
  document.querySelector(".kicker")!.textContent =
    five || research ? "Dutch TTF futures · 7 sessions" : "Dutch TTF futures";

  buttons.forEach((b, i) =>
    b.setAttribute("aria-pressed", String(i === (research ? 0 : five ? 1 : forward ? 3 : 2))),
  );
  get("metric").textContent = forward ? "Five physical signals" : "Direction accuracy";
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
  get("status").textContent = forward ? problem || (live?.agentFailed ? "Agent check failed" : "") : "";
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
