import chart from "./east-sea.svg";
import audit from "../data/ais-season.json";
import visits from "../data/yamal-visits.json";
import { viewHead } from "./viewHead";

const source = "https://github.com/kacytran1122/arctic-sea-ice/blob/main/";
export const gaspeil = (imo: string) => "https://www.gaspeil.nl/radar/schip/" + imo;
const trips = visits.matches;
export const visitFor = (voyage: string) => trips.find((row) => row.voyage === voyage);
const days = Object.entries(audit.days);
const checked = days.filter(([, row]) => Array.isArray(row));
const count = (field: number) =>
  checked.reduce((sum, [, row]) => sum + (row?.[field] ?? 0), 0).toLocaleString("en-US");
const stamp = (iso: string) =>
  new Date(iso + "T00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

const events: Record<string, number> = visits.daily;
function calendar() {
  return `<details class="ais-calendar"><summary><span class="legend26"><span>NOAA <b>${checked.length} days</b></span><span>Satellite <b>${visits.visits} events</b></span></span>
<span class="months">${["Jul", "Aug", "Sep", "Oct", "Nov"]
    .map((name, i) => {
      const rows = days.filter(([d]) => Number(d.slice(5, 7)) === i + 7);
      return `<span>${name}<span class="hatch" role="img" aria-label="${rows.filter(([, r]) => Array.isArray(r)).length} days scanned">${rows.map(([d, r]) => `<i class="${Array.isArray(r) ? "read" : ""}" title="${stamp(d)} · ${Array.isArray(r) ? r[0]!.toLocaleString("en-US") + " messages" : "Unavailable"}"></i>`).join("")}</span><span class="satline" role="img" aria-label="${rows.reduce((n, [d]) => n + (events[d] ?? 0), 0)} satellite events">${rows.map(([d]) => `<i class="${events[d] ? "seen" : ""}" title="${stamp(d)} · ${events[d] ?? 0} events"></i>`).join("")}</span></span>`;
    })
    .join("")}</span></summary>
<p>NOAA · ${checked.length} of ${days.length} days · ${count(0)} US coastal messages · ${count(1)} in the Bering search area · ${count(2)} vessel candidates. Grey means no file or no listed event. Satellite visits include return trips and anchorages.</p>
<p><a href="https://noaaocm.blob.core.windows.net/ais/csv2/csv2026/index.html">NOAA archive</a> · <a href="${source}web/data/ais-season.json">Daily counts</a></p></details>`;
}

function figure(i: number) {
  const t = trips[i]!;
  const anchor = t.imo === "9768382" && t.visit === "2026-10-30";
  // Approximate port centres on the regional chart. Never draw a line between events.
  const marker = new Map<string, [number, number]>([
    ["Zhoushan", [122.195, 30.026]],
    ["Taichung", [120.517, 24.29]],
  ]).get(t.port);
  const project = ([lon, lat]: [number, number]) => [(lon - 112) * 26, (38 - lat) * 30].join(" ");

  const url = gaspeil(t.imo);
  return `<div class="plot-window"><img src="${chart}" alt="Sabetta inset and East China Sea port locations">
<svg viewBox="0 0 660 480" aria-hidden="true">
${anchor ? '<g transform="translate(415.22 102)"><path d="M0 -8 L8 0 0 8 -8 0Z" fill="var(--miss-light)"/><text x="-17" y="7" text-anchor="end">Anchorage</text></g>' : ""}
${marker ? `<g transform="translate(${project(marker)})">` : '<g visibility="hidden">'}<circle r="17" fill="var(--ice-light)" fill-opacity=".24"/><circle r="8" fill="var(--ice-light)" stroke="var(--deep)" stroke-width="3"/><text x="20" y="7">${t.port}</text></g></svg>
</div><div class="visit-dates"><a href="https://tankermap.com/vessel/${t.imo}"><small>${stamp(t.day)} · Left</small>Sabetta</a>
${anchor ? `<a href="${url}"><small>23 Oct · Korea</small>Anchorage</a>` : ""}
<a href="${url}"><small>${stamp(t.visit)} · Visit</small>${t.port}</a></div>`;
}

export function portVisits() {
  const focus = Math.max(
    0,
    trips.findIndex((t) => t.slow),
  );
  return `${viewHead({
    id: "voyages-title",
    kicker: "Yamal LNG, satellite port visits, 2026",
    question: "Can ice forecasts flag slow LNG voyages?",
    verdict: "One slow trip. No alert.",
    note: `We could match ${trips.length} of 33 voyages to a port visit.`,
  })}<section class="pilot" aria-label="Matched voyages">
<div class="reading">
<div class="comparisons">${trips
    .map(
      (
        t,
        i,
      ) => `<button type="button" data-error="${t.alarm !== t.slow}" data-vessel="${i}" aria-pressed="${i === focus}">
<span class="shipname">${t.voyage.slice(8)}<b>${t.days} days</b></span>
<span class="ruler"><i style="width:${(100 * t.days) / 25}%"></i><em style="left:${(100 * (t.usual + 2)) / 25}%"></em></span>
<span class="reading-note">${t.port} · Slow above ${t.usual + 2}d <strong>${t.slow === t.alarm ? "Correct" : t.slow ? "Missed" : "False alarm"}</strong></span></button>`,
    )
    .join("")}</div>
<div class="visit-score">Ice model <b>${visits.score.correct}/${visits.score.n}</b> &nbsp; Seasonal baseline <b>${visits.score.baseline}/${visits.score.n}</b></div>
</div><div class="marine"><div class="plot-key">Reported stops <span>No AIS track</span></div><div class="chart-body" aria-live="polite">${figure(focus)}</div></div>
</section>
<div class="scope"><strong>88% detection remains unverified.</strong> No confirmed terminal arrivals among these 33.</div>
<details class="visit-notes"><summary>Port visit test · ${visits.score.detected} of ${visits.score.slow} detected</summary>
<p>Neither trip triggered an alert. Georgiy Brusilov crossed the cutoff by half a day. A one-day date difference could change that result. The marker on each bar is the historical arrival median plus two days. A port visit alone cannot confirm delivery.</p>
<p>${visits.visits} reported events across ${visits.ships} ships, starting ${stamp(visits.first)}. Only two matched a single departure and a named port under the <a href="${source}docs/yamal-tracks.md">test rules</a>. Baseline assumes ordinary duration.</p>
<p><a href="${source}data/yamal-visits.json">Gaspeil records</a> · Powered by <a href="https://globalfishingwatch.org/">Global Fishing Watch</a> · <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a> · <a href="https://www.naturalearthdata.com/">Natural Earth</a></p></details>
${calendar()}`;
}

export function bindVisits(root: HTMLElement) {
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-vessel]");
  buttons.forEach(
    (b, i) =>
      (b.onclick = () => {
        buttons.forEach((x) => x.setAttribute("aria-pressed", String(b === x)));
        root.querySelector(".chart-body")!.innerHTML = figure(i);
      }),
  );
}
