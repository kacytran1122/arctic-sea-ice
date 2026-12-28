import {showReplay} from "./replay";
import "@fontsource-variable/encode-sans/standard.css";
import "./style.css";
import "./observatory.css";
import * as Plot from "@observablehq/plot";
import { iceMap } from "./charts/map";
import { loadAll } from "./data";
import { byId, el, table, describeChart } from "./dom";
import { fullDate, shortDate, utc } from "./format";
import { aggregate, mean, type Data, type Mode, type Forecast } from "./periods";

const colors = ["#096688", "#009789", "#b66a18", "#7754ad"];
const seas = ["Kara", "Laptev", "East Siberian", "Chukchi"];
const leads = [1, 3, 7, 14];
const months = (d: string) =>
  utc(d.slice(0, 7) + "-01").toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const pct = (p: number) => (p < 0.01 ? "<1%" : p > 0.99 ? ">99%" : Math.round(p * 100) + "%");
const level = (v: number | null) => (v === null ? "—" : v.toFixed(1) + "%");
const txt = (id: string, s: string) => {
  byId(id).textContent = s;
};
function showForecast(data: Data) {
  const issue = data.issues.at(-1);
  if (!issue) {
    txt("issued", "Waiting for the first issue.");
    return;
  }
  const day = issue.issued.slice(0, 10);
  txt(
    "issued",
    (day === new Date().toISOString().slice(0, 10) ? "Issued " : "Last issue · ") +
      fullDate(day) +
      " · " +
      issue.issued.slice(11, 16) +
      " UTC",
  );
  txt(
    "basis",
    "Based on the " +
      fullDate(issue.input) +
      " observation. Each row uses " +
      issue.forecasts.map((f) => f.n).join(", ") +
      " historical pairs respectively.",
  );
  byId("leads").replaceChildren(
    ...issue.forecasts.map((f) => {
      const fill = el("i", {});
      fill.style.width = f.p * 100 + "%";
      return el(
        "div",
        { class: "leadRow" },
        el("strong", {}, "+" + f.lead + (f.lead === 1 ? " day" : " days")),
        el("span", {}, shortDate(f.target)),
        el("span", { class: "rail" }, fill),
        el("b", {}, pct(f.p)),
      );
    }),
  );
  byId("archive").replaceChildren(
    table(
      "Daily forecast archive",
      ["Issued UTC", "Lead", "Target", "Open chance", "Final path"],
      [...data.issues]
        .reverse()
        .flatMap((i) =>
          i.forecasts.map((f) => [
            i.issued.slice(0, 10),
            f.lead + "d",
            f.target,
            pct(f.p),
            f.score ? (f.score.actual ? "Open" : "Closed") : "Pending",
          ]),
        ),
    ),
  );
  const scored = data.issues.flatMap((i) => i.forecasts).filter((f) => f.score);
  byId("scores").replaceChildren(
    scored.length
      ? table(
          "All final scores",
          ["Lead", "Scored", "Brier", "Persistence"],
          leads.map((h) => {
            const s = scored.filter((f) => f.lead === h);
            return [
              h + "d",
              String(s.length),
              s.length ? mean(s.map((f) => f.score!.error)).toFixed(5) : "—",
              s.length ? mean(s.map((f) => f.score!.baseline)).toFixed(5) : "—",
            ];
          }),
        )
      : el("p", {}, "Live scores are pending final observations."),
  );
}
const series = [
  ["PCU483111483111", "US deep sea freight", "Index"],
  ["IGREA", "Bulk freight proxy", "% from trend"],
  ["PNGASEUUSDM", "European gas", "USD / MMBtu"],
  ["PNGASJPUSDM", "Japan LNG", "USD / MMBtu"],
] as const;
function markets(data: Data) {
  const dates = Array.from(new Set(series.flatMap(([id]) => Object.keys(data.feeds[id] ?? {}))))
    .sort()
    .reverse();
  byId("markets").replaceChildren(
    ...series.map(([id, name, unit]) => {
      const d = dates.find((m) => data.feeds[id]?.[m] != null);
      return el(
        "a",
        { href: "https://fred.stlouisfed.org/series/" + id },
        name + " ↗",
        el("b", {}, d ? data.feeds[id]![d]!.toFixed(2) : "—"),
        el("small", {}, d ? unit + " · " + months(d) : "Awaiting data"),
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
        fill: "#106b82",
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
async function start() {
  const [{ maps }, data] = await Promise.all([
    loadAll(),
    fetch("/data/observatory.json").then((r) => r.json() as Promise<Data>),
  ]);
  const last = data.ice.at(-1)!;
  if (!maps.latest || maps.latest.day !== last.day) throw Error("Observation mismatch");
  document.querySelector("main")!.hidden = false;
  txt(
    "stamp",
    "Satellite data through " +
      fullDate(last.day) +
      " · " +
      (last.final ? "Final" : "Preliminary") +
      " · 25 km grid",
  );
  txt("state", last.open === null ? "Unavailable" : last.open ? "Path detected" : "No open path");
  showForecast(data);
  showReplay().catch(()=>txt("sample","Historical data unavailable. Please reload."));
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
    if (width === map.clientWidth) return;
    width = map.clientWidth;
    map.replaceChildren(describeChart(iceMap(maps, maps.latest!, width), "Satellite ice map · " + last.day));
    draw(data, mode);
  }).observe(map);
}
start().catch((e) => {
  console.error(e);
  txt("stamp", "Observations could not load. Please refresh.");
});
