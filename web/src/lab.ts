import { viewHead } from "./viewHead";
import {logbook,bindLog} from "./logbook";
import { durationStrip, board, bindViews, type Arrivals } from "./arrivals";
import { bindImpact, impact, impactHead, type Impact, type Filter, type Audit } from "./impact";
import { summers, bindSummers, type Summer } from "./summers";
import { decade, bindDecade, type Decade } from "./decade";
import { observed, bindObserved, type Observed } from "./observed";
import { history, inspect, pipeline, type Network } from "./network";
import { iceMap } from "./charts/map";
import type { MapData, IceMap } from "./data";
import "./lab.css";

type Score = { n: number; ice: number; calendar: number; different: number };
type Track = {
  latest: null | {
    target: string;
    input: string;
    p: number;
    normal: number;
    ice: boolean;
    calendar: boolean;
    issued: string;
    price?: number;
    start: string;
  };
  score: Score;
  primary: Score;
};
type Lab = {
  arrivals: Arrivals;
  routes: Record<string, Record<string, { days: number; path: [number, number][] } | null>>;
  backup: number[][];
  capacity: number;
  live: {
    quotes?: [string, number][];
    checked: string;
    failed: boolean;
    day: Track;
    week: Track;
    month: Track;
    eu: [string, number];
  };
};
const date = (s: string) =>
  new Date(s.slice(0, 10) + "T00:00Z").toLocaleDateString("en-GB", {
    timeZone: "UTC",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const direction = (up: boolean) => (up ? "Higher" : "Flat / lower");
const pct = (x: number) => (100 * x).toFixed(1) + "%";
function record(s: Score) {
  return s.n
    ? `Ice ${pct(s.ice / s.n)} · Calendar ${pct(s.calendar / s.n)} · ${s.different} different calls in ${s.n}`
    : "Awaiting first result";
}
function plot(q: [string, number][]) {
  if (q.length < 2) return "";
  const y = q.map((row) => row[1]),
    low = Math.min(...y),
    range = Math.max(...y) - low || 1;
  const points = y.map((v, i) => `${(i * 300) / (y.length - 1)},${56 - (50 * (v - low)) / range}`);
  return `<svg preserveAspectRatio="none" viewBox="-4 0 309 62" role="img" aria-label="Last ${q.length} gas quotes, €${low.toFixed(2)} to €${Math.max(...y).toFixed(2)}"><path d="M0 62 L${points.join(" ")} L300 62 Z" fill="var(--wash)"/><polyline points="${points.join(" ")}" fill="none" stroke="var(--ice)" stroke-width="2"/>${points.map((point, i) => `<circle cx="${point.split(",")[0]}" cy="${point.split(",")[1]}" r="${i === points.length - 1 ? 3 : 2}" fill="var(--ice)"><title>${date(q[i]![0])} · €${y[i]}</title></circle>`).join("")}</svg>`;
}
export async function showLab(maps: MapData) {
  const response = await fetch("/data/lab.json");
  if (!response.ok) throw Error("Missing simulation");
  const { routes, live, backup, capacity, arrivals }: Lab = await response.json();
  const network: Network = await (await fetch("/network.json")).json();
  const flows: Observed | null = await fetch("/observed.json")
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
  const longer: Decade | null = await fetch("/decade.json")
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
  const yamal: Summer[] | null = await fetch("/yamal-summers.json")
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
  const nine: Summer | null = await fetch("/eu-nine.json")
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
  const [audit, impacts, filter]: [Audit | null, Impact | null, Filter | null] = await Promise.all([
    fetch("/scheduled-delay.json")
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null),
    fetch("/ice-impact.json")
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null),
    fetch("/voyage-alerts.json")
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null),
  ]);
  const q = live.quotes ?? [],
    last = q.at(-1),
    w = live.day.latest,
    m = live.month.latest;
  const stale =
    live.failed ||
    !last ||
    Date.now() - Date.parse(last[0]) > 8 * 86400000 ||
    Date.now() - Date.parse(live.checked) > 86400000;
  const frames: IceMap[] = [maps.latest!, ...Object.values(maps.years).reverse()].filter(
    (f) => f && routes[f.day],
  );
  const root = document.getElementById("lab")!;
  root.innerHTML = `
<div class="switch view-switch picker" role="group" aria-label="Voyages view"><button data-open="ports" aria-pressed="true">Voyages</button><button data-open="history" aria-pressed="false">Ice test</button><button data-open="sim" aria-pressed="false">Simulator</button></div>
<div data-view="ports">${logbook()}${arrivals ? board(arrivals) : "Arrival feed unavailable"}</div>
<div data-view="history" hidden>${impacts ? impactHead(impacts) : ""}
${impacts ? impact(impacts, filter, audit) : "Shipping tests unavailable"}
<h3 class="part">Live test, 2026</h3>${durationStrip()}
</div><div data-view="sim" hidden>${viewHead({
    id: "sim-title",
    kicker: "Live gas direction calls, plus a simulation",
    question: "What if LNG goes east?",
    note: "More open water could send cargoes to Asia, leaving Europe to buy replacements.",
  })}<div class="labgrid livepanel">
<div><div class="caption">German gas · THE day-ahead</div>
<div class="quote">${last ? "€" + last[1].toFixed(2) : "—"} <small>/ MWh</small></div>
${plot(q)}<div class="labrow"><small>${q.length ? date(q[0]![0]) : ""}</small><small>${last ? date(last[0]) : "No quote"}</small></div></div>
<div><div class="caption">1 day · Ice trend · ${w ? date(w.target) : "Waiting for ice"}</div>
${
  w
    ? `<div class="calls"><div>Calendar<b>${direction(w.calendar)}</b></div><div>Calendar + ice<b>${direction(w.ice)}</b></div></div>
<small>Open chance ${pct(w.p)} · usual ${pct(w.normal)} · ice map ${date(w.input)}</small>`
    : ""
}
<div class="track-record">${record(live.day.score)}</div>
<small>${w ? `Saved ${date(w.issued)} against €${w.price?.toFixed(2)} on ${date(w.start)}` : "One-day outlook"}</small></div></div>
<details><summary>7 days · ${live.week.latest ? date(live.week.latest.target) : "Pending"} · ${record(live.week.score)}</summary>
<p>${live.week.latest ? `Calendar ${direction(live.week.latest.calendar)} · With ice ${direction(live.week.latest.ice)} · Saved ${date(live.week.latest.issued)}` : "Pending"}</p></details>
<details><summary>European gas · ${live.eu[0]} · $${live.eu[1].toFixed(2)}/MMBtu &nbsp; · &nbsp; Monthly test</summary>
<p>${m ? `${m.target} · Calendar ${direction(m.calendar)} · With ice ${direction(m.ice)}` : "First forecast due at month-end."}</p>
<p>Aug–Oct · ${record(live.month.primary)}<br>All months · ${record(live.month.score)}</p></details>
<div class="labhead"><h3>Send cargoes east</h3><span class="caption">Simulation only</span></div>
<div class="labgrid">
<div><div class="labrow"><label for="frame">Satellite map</label><select id="frame">${frames.map((f, i) => `<option value="${i}" ${i === 1 ? "selected" : ""}>${i ? "" : "Latest · "}${date(f.day)}</option>`).join("")}</select></div>
<div id="polar" role="img" aria-label="Observed Arctic ice and simulated eastbound path"></div>
<div class="labrow"><small>Water <span class="icekey"></span> Ice</small><strong id="passage"></strong></div></div>
<div><div class="labrow map-title"><label for="scope">Gas network</label><select id="scope"><option value="eu">Europe · 10% spare</option><option value="de">Germany only</option></select></div>
<canvas id="pipes" width="1700" height="1168" role="img" aria-label="European pipelines with simulated LNG replacement flows"></canvas>
<div class="labrow"><small id="flowkey">Green · flow &nbsp; Orange · LNG</small><small>6,323 segments</small></div></div></div>
<div class="controls-eu">
<div><label for="offset">Ice change <output id="delta"></output></label>
<input id="offset" type="range" min="-20" max="20" step="20" value="0"></div>
<div><label for="cargo">Cargoes if open <output id="ships"></output></label>
<input id="cargo" type="range" min="0" max="12" value="3">
<div id="de-options" hidden><label for="spare">Spare capacity <output id="room"></output></label>
<input id="spare" type="range" min="0" max="4" value="2"></div></div>
<div class="impact" aria-live="polite"><small>Extra replacement cost · 30 days</small>
<div class="quote" id="cost"></div>
<div class="supply"><i></i><i></i></div>
<div class="labrow"><small id="lngvol"></small><small id="premium"></small></div></div>
</div>
<details id="gas-studies"><summary>Gas &amp; pipeline studies</summary><details id="gas-replay"><summary>European gas · Yamal cargoes &amp; pipelines</summary>${yamal ? summers(!!nine) : ""}</details>
${longer ? '<details id="past"><summary>Pipeline history · 2004–26</summary>' + decade(longer) + "</details>" : ""}
<details id="oldflows"><summary>Original 12 calls · Flows &amp; LNG destinations</summary>
${flows ? observed(flows) : "<p>Observed flows unavailable</p>"}</details>
<details id="earlier"><summary>Simulated network · 69 months · 2004–26</summary>${history(network)}</details>
</details>
<details><summary>How it works &amp; data sources</summary>
<p>More open water could send cargoes to Asia, leaving Europe to buy replacements. The sliders never change saved forecasts.</p>
<p><a href="https://nsidc.org/data/g02202/versions/6">NOAA/NSIDC</a> and <a href="https://nsidc.org/data/g10016/versions/4">near-real-time ice</a> · The map stays observed. The line uses <a href="https://bas-logist.github.io/PolarRoute/">PolarRoute</a> research ship speeds, 1 m ice at 900 kg/m³, band midpoints and a 25 km grid. Above 80% is blocked. Static gate-to-gate path, no weather or escorts. Not for navigation.</p>
<p>Europe · <a href="https://zenodo.org/records/4767098">SciGRID_gas IGGIELGN 1.1.2</a> (Diettrich, Pluta &amp; Medjroubi, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>), adapted geometry. ${network.nodes.toLocaleString("en-US")} nodes, ${network.terminals} terminals, ${network.sites} German demand sites. Fixed 10% spare pipe and terminal capacity. Simulated flows only, no historical utilisation or pressure physics.</p>
<p>Germany only · <a href="https://github.com/PyPSA/pypsa-eur">PyPSA-Eur</a> · German operating LNG terminals from Global Energy Monitor, May 2024 (${(capacity / 1000).toFixed(1)} GW). Reduced single-market PyPSA dispatch. Assume 1 TWh per cargo if a path exists, backup at a 30% premium over the displayed German quote. No diversion means zero extra cost. This is a scenario, not a gas price forecast.</p>
<p><a href="https://www.bundesnetzagentur.de/DE/Gasversorgung/aktuelle_gasversorgung/_svg/Gaspreise/Gaspreise.html">Bundesnetzagentur</a> · German working-day prices. Seven-day calls overlap. The calendar uses earlier years. Ice adds the difference between the satellite-trained Extra Trees opening probability and seasonal norms. <a href="https://fred.stlouisfed.org/series/PNGASEUUSDM">IMF European gas</a> updates monthly. <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/live-gas.md">Scoring rules</a></p></details></div>`;
  bindViews(root);
  bindLog(root);
  if (impacts) bindImpact(root, impacts, filter, audit);
  if (yamal) bindSummers(root, nine ? [...yamal, nine] : yamal);
  if (longer) bindDecade(root, longer);
  if (flows) bindObserved(root, flows);
  inspect(root, network);
  const get = (id: string) => root.querySelector<HTMLElement>("#" + id)!;
  const val = (id: string) => Number((get(id) as HTMLInputElement).value);
  const text = (id: string, value: string) => {
    get(id).textContent = value;
  };
  const hint = document.createElement("small");
  hint.textContent = `${stale ? "Delayed data · " : ""}Gas check · ${date(live.checked)} · ${live.checked.slice(11, 16)} UTC`;
  root.querySelector(".livepanel > div")!.append(hint);
  let countNow = 0;
  let repaint: (() => void) | undefined;
  pipeline(get("pipes") as HTMLCanvasElement, () => countNow)
    .then((paint) => {
      repaint = paint;
    })
    .catch(() => text("flowkey", "Map unavailable"));
  let previous = "";
  function draw() {
    const f = frames[val("frame")]!,
      offset = val("offset"),
      route = routes[f.day]![String(offset)],
      map = get("polar");
    const key = [f.day, offset, map.clientWidth].join();
    if (map.clientWidth && previous !== key) {
      map.replaceChildren(iceMap(maps, { ...f, path: route?.path ?? null }, map.clientWidth));
      previous = key;
    }
    const cargo = val("cargo"),
      idx = val("spare"),
      count = route ? cargo : 0,
      eu = (get("scope") as HTMLSelectElement).value === "eu",
      expensive = eu ? network.backup[count]! : backup[idx]![count]!,
      regular = count - expensive;
    get("de-options").hidden = eu;
    countNow = eu ? count : 0;
    repaint?.();
    if (repaint) text("flowkey", eu ? "Green · flow   /   Orange · LNG" : "Germany only · pipes excluded");
    text("delta", offset === 0 ? "Observed" : (offset > 0 ? "+" : "") + offset + " pp");
    text("ships", String(cargo));
    text("room", [0, 5, 10, 20, 40][idx] + "%");
    text("passage", route ? route.days.toFixed(1) + " days east" : "No path");
    text("cost", last ? "€" + (expensive * last[1] * 0.3).toFixed(1) + "m" : "Unavailable");
    text("lngvol", regular.toFixed(2) + " TWh LNG");
    text("premium", expensive.toFixed(2) + " TWh backup");
    root
      .querySelectorAll<HTMLElement>(".supply i")
      .forEach((el, i) => (el.style.width = ((i ? expensive : regular) / Math.max(count, 1)) * 100 + "%"));
  }
  root.addEventListener("input", draw);
  new ResizeObserver(draw).observe(get("polar"));
  draw();
}
