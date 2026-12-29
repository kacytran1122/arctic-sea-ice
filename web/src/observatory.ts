import { showDailyTTF } from "./dailyTTF";
import { showDated } from "./dated";
import { showControls } from "./controls";
import { showChain } from "./chain";
import {showSpread} from "./spread";
import { showLab } from "./lab";
import { showModels } from "./gasModels";
import { showGas } from "./gas";
import { showCombined } from "./combined";
import { showShips } from "./vessels";
import { showCharters } from "./charters";
import { showLNG } from "./lng";
import { showYamal } from "./yamal";
import { showSignals } from "./signals";
import { showReplay } from "./replay";
import "@fontsource-variable/encode-sans/standard.css";
import "./style.css";
import "./observatory.css";
import "./journal.css";
import "./ocean.css";
import "./logbook.css";
import "./theme.css";
import "./nav.css";
import "./studies.css";
import { logbook, bindLog } from "./logbook";
import * as Plot from "@observablehq/plot";
import { iceMap } from "./charts/map";
import { loadAll } from "./data";
import { byId, el, table, describeChart } from "./dom";
import { fullDate, shortDate, utc } from "./format";
import { aggregate, mean, pairedScores, type Data, type Mode, type Forecast } from "./periods";

const colors = ["#096688", "#009789", "#b66a18", "#7754ad"];
const seas = ["Kara", "Laptev", "East Siberian", "Chukchi"];
const leads = [1, 3, 7, 14];
const months = (d: string) =>
  utc(d.slice(0, 7) + "-01").toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const pct = (p: number) => (p < 0.01 ? "<1%" : p > 0.99 ? ">99%" : (p * 100).toFixed(1) + "%");
const level = (v: number | null) => (v === null ? "—" : v.toFixed(1) + "%");
const txt = (id: string, s: string) => {
  byId(id).textContent = s;
};
function showForecast(data: Data) {
  const issue = data.issues.at(-1);
  if (!issue) {
    txt("issued", "Waiting for the first pair.");
    return;
  }
  const date = issue.issued.slice(0, 10);
  txt("issued", "Forecasts for the days ahead · Issued " + fullDate(date) + " UTC");
  txt(
    "basis",
    "Both use the " +
      fullDate(issue.input) +
      " map. Original issued at " +
      issue.issued.slice(11, 16) +
      " UTC. " +
      (issue.trendIssued
        ? "Ice trend issued at " + issue.trendIssued.slice(11, 16) + " UTC."
        : "Ice trend pending."),
  );
  const paired = issue.forecasts.every((f) => f.trend !== undefined);
  const chance = (v: number | undefined) => (v === undefined ? "—" : pct(v));
  byId("leads").replaceChildren(
    table(
      "Chance of an open route",
      ["Ahead", "Target", "Original", "Ice trend"],
      issue.forecasts.map((f) => [
        f.lead + (f.lead === 1 ? " day" : " days"),
        shortDate(f.target),
        pct(f.p),
        chance(f.trend) + (f.fallback ? "*" : ""),
      ]),
    ),
  );
  const agreement = issue.forecasts.filter((f) => f.p >= 0.5 === f.trend! >= 0.5).length;
  txt(
    "outlook-note",
    issue.forecasts.some((f) => f.fallback)
      ? "* Missing ice history. Ice trend copied the original forecast."
      : !paired
        ? "Waiting for the second forecast."
        : issue.forecasts.every((f) => f.p < 0.01 && f.trend! < 0.01)
          ? "Both models see less than a 1% chance of open water on each target date."
          : "The models agree on " + agreement + " of 4 dates using a 50% cutoff for an open route.",
  );
  byId("archive").replaceChildren(
    table(
      "Daily forecast archive",
      ["Issued UTC", "Ahead", "Target", "Original", "Ice trend", "Observed"],
      [...data.issues]
        .reverse()
        .flatMap((i) =>
          i.forecasts.map((f) => [
            i.issued.slice(0, 10),
            f.lead + "d",
            f.target,
            pct(f.p),
            chance(f.trend) + (f.fallback ? "*" : ""),
            f.score ? (f.score.actual ? "Open" : "Closed") : "Pending",
          ]),
        ),
    ),
  );
  const all = data.issues.flatMap((i) => i.forecasts);
  const filter = byId<HTMLSelectElement>("horizon");
  let mode: Mode = "Daily";
  const buttons = document.querySelectorAll("#accuracy-switch button");
  const percent = (n: number | null) => (n === null ? "—" : (n * 100).toFixed(1) + "%");
  function render() {
    const { rows, total } = pairedScores(all, mode, Number(filter.value));
    const label = (day: string) =>
      mode === "Monthly" ? months(day) : shortDate(day) + ", " + day.slice(0, 4);
    const earliest = all
      .filter((f) => f.trend !== undefined && (!Number(filter.value) || f.lead === Number(filter.value)))
      .map((f) => f.target)
      .sort()[0];
    const head = mode === "Daily" ? "Target day" : mode === "Weekly" ? "Week of" : "Month";
    const summary = total.n + " confirmed · " + total.pending + " pending";
    txt(
      "score-note",
      summary +
        (total.n
          ? " · Since " + fullDate(data.issues[0]!.issued.slice(0, 10)) + "."
          : " · Waiting for final satellite data" +
            (earliest ? " starting with " + fullDate(earliest) + "." : ".")),
    );
    const lines = rows.map((r) => [
      label(r.day),
      percent(r.original.accuracy),
      percent(r.trend.accuracy),
      String(r.n),
      String(r.pending),
    ]);
    if (total.n)
      lines.unshift([
        "All dates",
        percent(total.original.accuracy),
        percent(total.trend.accuracy),
        String(total.n),
        String(total.pending),
      ]);
    byId("live-table").replaceChildren(
      table("Matched forecast accuracy", [head, "Original", "Ice trend", "Scored", "Pending"], lines),
    );
    txt(
      "live-help",
      "Accuracy is the percentage of correct open or closed calls. " +
        (mode === "Weekly" ? "Weeks start Monday. " : "") +
        (total.n && !total.open ? "No confirmed open days yet. " : "") +
        (total.fallbacks ? total.fallbacks + " paired forecasts used the original as a fallback. " : "") +
        "Only dates with forecasts from both models count.",
    );
    const errorRows = [{ ...total, day: "" }, ...rows].flatMap((r) =>
      (["original", "trend"] as const).map((key) => {
        const s = r[key];
        return [
          r.day ? label(r.day) : "All dates",
          key === "original" ? "Original" : "Ice trend",
          r.n ? s.correct + " / " + r.n : "—",
          r.open ? s.hits + " / " + r.open + " (" + percent(s.recall) + ")" : "—",
          r.n ? String(s.falseAlarms) : "—",
          s.brier === null ? "—" : s.brier.toFixed(5),
        ];
      }),
    );
    byId("live-errors").replaceChildren(
      table(
        "Paired error details",
        [head, "Model", "Correct", "Open days caught", "False alarms", "Brier"],
        errorRows,
      ),
    );
  }
  buttons.forEach((b) =>
    b.addEventListener("click", () => {
      mode = b.textContent as Mode;
      buttons.forEach((other) => other.setAttribute("aria-pressed", String(other === b)));
      render();
    }),
  );
  filter.onchange = render;
  render();
}
const series = [
  ["PCU483111483111", "US deep sea freight", "Index"],
  ["IGREA", "Bulk freight proxy", "Index"],
  ["PNGASEUUSDM", "European gas", "USD / MMBtu"],
  ["PNGASJPUSDM", "Asian LNG", "USD / MMBtu"],
] as const;
function markets(data: Data) {
  const dates = Array.from(new Set(series.flatMap(([id]) => Object.keys(data.feeds[id] ?? {}))))
    .sort()
    .reverse();
  byId("markets").replaceChildren(
    ...series.map(([id, name, unit]) => {
      const d = dates.find((m) => data.feeds[id]?.[m] != null);
      let change = "Prior month unavailable";
      if (d) {
        const prior = utc(d + "-01");
        prior.setUTCMonth(prior.getUTCMonth() - 1);
        const prev = data.feeds[id]?.[prior.toISOString().slice(0, 7)];
        const current = data.feeds[id]![d]!;
        if (prev !== undefined && (id === "IGREA" || prev !== 0)) {
          const delta = id === "IGREA" ? current - prev : 100 * (current / prev - 1);
          change =
            (delta > 0 ? "+" : "") +
            delta.toFixed(1) +
            (id === "IGREA" ? " pts" : "%") +
            " vs " +
            months(prior.toISOString().slice(0, 7));
        }
      }
      return el(
        "a",
        { href: "https://fred.stlouisfed.org/series/" + id },
        name,
        el("b", {}, d ? data.feeds[id]![d]!.toFixed(2) : "—"),
        el("small", {}, d ? unit + " · " + months(d) : "Awaiting data"),
        el("span", { class: "change" }, change),
      );
    }),
  );
  byId("marketTable").replaceChildren(
    table(
      "Monthly markets",
      ["Month", ...series.map((s) => s[1])],
      dates.map((m) => [months(m), ...series.map(([id]) => data.feeds[id]?.[m]?.toFixed(2) ?? "—")]),
    ),
  );
}
function metric(s: Forecast[], h: number) {
  const group = s.filter((f) => f.lead === h);
  return group.length ? mean(group.map((f) => f.score!.error)).toFixed(5) + " (n=" + group.length + ")" : "—";
}
function draw(data: Data, mode: Mode) {
  const rows = aggregate(data, mode);
  const label = (d: string) => (mode === "Monthly" ? months(d) : shortDate(d));
  const visible = rows.slice(-(mode === "Daily" ? 28 : mode === "Weekly" ? 16 : 12));
  const last = visible.at(-1)!;
  const port = rows.findLast((r) => r.count !== null);
  const days = visible.map((r) => r.day);
  txt(
    "range",
    mode === "Daily"
      ? "Last 28 observation days"
      : mode === "Weekly"
        ? "Last 16 weeks · Monday starts"
        : "Last 12 calendar months",
  );
  const w = byId("icePlot").clientWidth;
  const opts: Plot.PlotOptions = {
    width: w,
    height: 178,
    marginTop: 12,
    marginLeft: 39,
    marginRight: 23,
    x: {
      type: "point",
      domain: days,
      ticks: days.filter((_, i) => i % Math.ceil(days.length / (w < 400 ? 3 : 5)) === 0),
      tickFormat: label,
      label: null,
      tickSize: 0,
    },
    y: { grid: true, label: null, ticks: 4 },
  };
  const points = visible.flatMap((r) => r.seas.map((value, i) => ({ day: r.day, value, name: seas[i]! })));
  const plot = Plot.plot({
    ...opts,
    y: { ...opts.y, domain: [0, 100], tickFormat: (v) => v + "%" },
    color: { domain: seas, range: colors },
    marks: [
      Plot.line(points, { x: "day", y: "value", stroke: "name", strokeWidth: 2.3 }),
      Plot.dot(points, {
        x: "day",
        y: "value",
        fill: "name",
        r: 2.6,
        title: (d) => d.name + " · " + label(d.day) + " · " + level(d.value),
      }),
    ],
  });
  byId("icePlot").replaceChildren(
    describeChart(plot, "Average ice concentration by sea. Values in the period table."),
  );
  const bars = Plot.plot({
    ...opts,
    x: { ...opts.x, type: "band" },
    marks: [
      Plot.barY(visible, {
        x: "day",
        y: "count",
        fill: "var(--ice)",
        rx: 2,
        title: (r) => label(r.day) + " · " + r.count + " port calls",
      }),
      Plot.ruleY([0]),
    ],
  });
  byId("portPlot").replaceChildren(
    describeChart(bars, "Total calls at five ports for periods with reported counts."),
  );
  const legend = (names: string[], values: string[], date: string) => [
    el("small", {}, date),
    ...names.map((n, i) => {
      const name = el("span", {}, n);
      if (names === seas) name.style.borderLeft = "4px solid " + colors[i];
      return el("div", { class: "stat" }, name, el("b", {}, values[i]!));
    }),
  ];
  const caption = (r: typeof last, n: number) =>
    label(r.day) + " · " + n + "/" + r.total + (r.total === 1 ? " day reported" : " days reported");
  byId("seas").replaceChildren(...legend(seas, last.seas.map(level), caption(last, last.iceDays)));
  byId("ports").replaceChildren(
    ...(port
      ? legend(data.ports, port.ports.map(String), caption(port, port.portDays))
      : [el("p", {}, "Awaiting complete port counts.")]),
  );
  const through = Object.keys(data.feeds.calls ?? {})
    .sort()
    .at(-1);
  txt(
    "coverage",
    (through ? "PortWatch through " + fullDate(through) + ". " : "") +
      "Calls include local traffic. Blank periods lack reports. Ice is averaged and calls are summed over reported days only.",
  );
  byId("records").replaceChildren(
    table(
      "Observations by period",
      ["Starting", "Open / observed", ...seas, "Calls", "Port days", ...leads.map((h) => h + "d Brier")],
      rows
        .reverse()
        .map((r) => [
          r.day,
          r.open + " / " + r.iceDays,
          ...r.seas.map(level),
          String(r.count ?? "—"),
          r.portDays + "/" + r.total,
          ...leads.map((h) => metric(r.scored, h)),
        ]),
    ),
  );
}
function offlineLab() {
  const root = byId("lab");
  root.innerHTML = logbook() + '<p>Live feeds unavailable. <a href="">Reload</a></p>';
  bindLog(root);
}
async function start() {
  const [{ maps, site }, data] = await Promise.all([
    loadAll(),
    fetch("/data/observatory.json").then((r) => r.json() as Promise<Data>),
  ]);
  const last = data.ice.at(-1)!;
  showLab(maps).catch((error) => {
    console.error(error);
    offlineLab();
  });
  if (!maps.latest || maps.latest.day !== last.day) throw Error("Observation mismatch");

  txt(
    "stamp",
    "Satellite data through " +
      fullDate(last.day) +
      " · " +
      (last.final ? "Final" : "Preliminary") +
      " · 25 km grid",
  );
  txt("state", last.open === null ? "Unavailable" : last.open ? "Path detected" : "No open path");
  const links = site.priceTest.links;
  const matches = links.filter((l) => l.forecastFound).length;
  txt(
    "seasonal-price",
    "The separate seasonal study predicted " +
      matches +
      " of " +
      links.length +
      " freight and gas price changes tested through " +
      site.priceTest.through +
      ".",
  );
  const priceReady = showSignals().catch(() => {
    txt("signals-head", "Price comparison unavailable");
  });
  const yamalReady = showYamal().catch(() => {
    txt("yamal-count", "Results unavailable");
  });
  showForecast(data);
  const replayReady = showReplay().catch(() => txt("sample", "Historical data unavailable. Please reload."));
  markets(data);
  let mode: Mode = "Daily";
  const buttons = document.querySelectorAll("#switch button");
  buttons.forEach((b) =>
    b.addEventListener("click", () => {
      mode = b.textContent as Mode;
      buttons.forEach((other) => other.setAttribute("aria-pressed", String(other === b)));
      draw(data, mode);
    }),
  );
  const map = byId("satellite");
  let width = 0;
  new ResizeObserver(() => {
    if (!map.clientWidth || width === map.clientWidth) return;
    width = map.clientWidth;
    map.replaceChildren(describeChart(iceMap(maps, maps.latest!, width), "Satellite ice map · " + last.day));
  }).observe(map);
  new ResizeObserver(() => {
    if (byId("icePlot").clientWidth) draw(data, mode);
  }).observe(byId("icePlot").parentElement!);
  await Promise.all([priceReady, replayReady, yamalReady]);
}
showControls(byId("control-study"));
showChain(byId("chain"));
showDated(byId("dated"));
showDailyTTF();
const topLinks = document.querySelectorAll<HTMLAnchorElement>(".study-nav a");
const execution = byId("execution");
const subLinks = Array.from(execution.querySelectorAll("a"));
const views = [topLinks[0]!, ...subLinks, ...document.querySelectorAll<HTMLAnchorElement>('#experiment-library a[href^="#"]')];
function navigate() {
  const active = views.find(a=>a.hash===location.hash) ?? views[0]!;
  const analysis = subLinks.includes(active);
  execution.hidden=!analysis;
  if (active.hash==="#spread") void showSpread();
  for(const link of views) {
    byId(link.hash.slice(1)).hidden = active!==link;
    if(active===link)link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  }
  topLinks.forEach((a,i)=>{
    if(i===Number(analysis))a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  });
  window.scrollTo(0,0);
}
navigate();
/** Browsers drop focus when a link changes the view. Put it at the start of the new one. */
function keepFocus() {
  const at = document.activeElement;
  if (!at || at === document.body || at.closest("[hidden]")) byId("main").focus({ preventScroll: true });
}
window.addEventListener("hashchange", () => {
  navigate();
  keepFocus();
});
// The address holds the current view, so skipping must not change it.
document.querySelector<HTMLAnchorElement>(".skip")!.onclick = (event) => {
  event.preventDefault();
  byId("main").focus();
};
showModels().catch(() => txt("model-status", "Model study unavailable. Refresh to retry."));
showGas().catch(() => txt("gas-status", "Gas replay unavailable. Refresh to retry."));
showCombined().catch(() => txt("blend-status", "Comparison unavailable. Refresh to retry."));
showShips().catch(() => txt("ship-title", "Voyage data unavailable. Refresh to retry."));
showCharters().catch(() => txt("charter-title", "Charter history unavailable. Refresh to retry."));
showLNG().catch(() => txt("lng-title", "Shipping study unavailable. Refresh to retry."));
start().catch((e) => {
  console.error(e);
  if (!byId("lab").querySelector(".ledger")) offlineLab();
  txt("stamp", "Observations could not load. Please refresh.");
});
