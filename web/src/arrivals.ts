import duration from "../data/yamal-duration.json";
import audit from "../data/yamal-audit.json";
import "./arrivals.css";
type Call = {
  port: "UK" | "FR";
  name: string;
  origin: string;
  eta: string;
  actual?: string;
  berth?: string;
  seen: string;
  minutes?: number;
  status: string;
  changes: { eta: string }[];
};
type Health = { checked?: string; failed: boolean };
type Passage = { imo: string; name: string; departed: string; port?: string; eta?: string; arrival?: string };
type Watch = {
  areas: { area: string; ports: Record<string, Health>; eta: number; entries: number }[];
  matches: Passage[];
  trips: Passage[];
  origin: Health;
  historyFailed: number;
  japan: Health[];
  berths: { name: string; prior: string; planned?: string; actual?: string }[];
};
export type Arrivals = {
  watch: Watch;
  calls: Call[];
  east: { month: string; url: string; ships: string[] }[];
  taiwan: {
    feeds: Record<string, { checked?: string; failed: boolean; lng: number }>;
    matches: {
      port: string;
      imo: string;
      name: string;
      review: boolean;
      estimates: { time: string }[];
      actual: { time: string } | null;
    }[];
  };
  sources: Record<string, { failed: boolean; checked?: string }>;
  arrived: number;
  missing: number;
  latest?: { saved: string; eligible: boolean; alert: boolean | null };
  arctic: { calls: number; late: number; detected: number; falseAlarms: number };
};
const esc = (s: string) => s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
function when(s?: string) {
  if (!s) return "—";
  return new Date(s.slice(0, 16) + "Z")
    .toLocaleString("en-GB", {
      timeZone: "UTC",
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    })
    .replace(",", "");
}
function row(c: Call) {
  const diff =
    c.minutes == null
      ? c.status === "missing"
        ? "Unknown"
        : "Pending"
      : c.minutes === 0
        ? "On time"
        : (c.minutes > 0 ? "+" : "−") + (Math.abs(c.minutes) / 60).toFixed(1) + " h";
  return `<details class="call"><summary><span>${esc(c.name)}<small>${c.port === "FR" ? "Montoir" : "Milford Haven"}</small></span><span>${when(c.eta)}</span><span>${when(c.actual)}</span><span>${diff}</span></summary>
 <div>From ${esc(c.origin)} · First seen ${when(c.seen)} UTC<br>Latest ETA ${when(c.changes.at(-1)?.eta ?? c.eta)} · ${c.changes.length} revisions${c.port === "FR" ? " · Berthed " + when(c.berth) : ""}</div></details>`;
}
function monitoring(w: Watch) {
  const ports = w.areas.flatMap((x) => Object.values(x.ports));
  const ready = (v: Health) => !v.failed && !!v.checked && Date.now() - Date.parse(v.checked) < 43200000;
  const ok = ports.filter(ready).length;
  const checked = ports
    .map((v) => v.checked)
    .filter(Boolean)
    .sort()[0];
  const health = ok === ports.length && ready(w.origin) && !w.historyFailed && w.japan.every(ready);
  const clock = (s?: string) => (s ? when(s) : "—");
  const line = (t: Passage) =>
    `<div class="route-row"><a href="https://tankermap.com/vessel/${esc(t.imo)}">${esc(t.name)}</a><span>${clock(t.departed)}</span><span>${t.port ? esc(t.port.replace("-lng", "")) : "—"}</span><span>${clock(t.eta)}</span><span>${clock(t.arrival)}</span></div>`;
  return `<div id="screen">
 <div class="labrow"><strong>Sabetta → Asia</strong><small>${health ? "Checked" : "Partial feeds"} · ${clock(checked)} UTC</small></div>
 <div class="stats"><div>${w.trips.length}<small>All sailings · 30d</small></div><div>${w.matches.filter((m) => w.trips.some((t) => t.imo === m.imo && t.departed === m.departed)).length}<small>Asia links*</small></div><div>${ok}/${ports.length}<small>Boards read</small></div></div>
 <details id="recent"><summary>Sabetta departures</summary>
 <div class="route-scroll"><div class="route-row"><span>Ship</span><span>Left</span><span>Port</span><span>First ETA</span><span>Arrival</span></div>
 ${w.trips.map((t) => line(w.matches.find((m) => m.imo === t.imo && m.departed === t.departed) ?? t)).join("")}</div>
 <p>A dash means unknown. Listed departures include all routes.</p></details>
 ${w.matches.length ? `<details><summary>All possible matches · ${w.matches.length}</summary><div class="route-scroll"><div class="route-row"><span>Ship</span><span>Left</span><span>Port</span><span>First ETA</span><span>Arrival</span></div>${w.matches.map(line).join("")}</div></details>` : ""}
 <div class="zone-row"><span>All LNG ships</span><span>Feeds</span><span>ETAs</span><span>Entries · 30d</span></div>
 ${w.areas
   .map(
     (r) =>
       `<details><summary class="zone-row"><span>${r.area}</span><span>${Object.values(r.ports).filter(ready).length}/${Object.keys(r.ports).length}</span><span>${r.eta}</span><span>${r.entries}</span></summary><div class="port-links">${Object.entries(
         r.ports,
       )
         .map(
           ([p, h]) =>
             `<a href="https://tankermap.com/port/${p}">${p.replace("-lng", "")}${ready(h) ? "" : " (stale)"}</a>`,
         )
         .join(
           " · ",
         )}</div>${r.area === "Japan" ? `<p><a href="https://www.port.city.yokohama.lg.jp/APP/Pcom0010OpenIndex_acce">Yokohama berth board ↗</a> · ${w.japan.every(ready) ? "Checked" : "Partial"}</p>${w.berths.map((b) => `<p>${esc(b.name)} · Plan ${clock(b.planned)} · Actual ${clock(b.actual)} JST</p>`).join("")}` : ""}</details>`,
   )
   .join("")}
 <small>*Possible vessel matches only. Port data are incomplete.</small>
 <details><summary>Sources &amp; limits</summary><p><a href="https://tankermap.com/port/yamal-lng">TankerMap</a> · Ship IDs link Yamal departures to the next reported port within 1–60 days. First observed ETAs can change. The country rows cover all LNG carriers. Online counts include responsive boards with no records.</p>
 <p>Yokohama’s planned and actual berthing times are separate from port entry. Only original schedules saved by departure qualify for the delay test. <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/east-ports.md">Method ↗</a></p></details>
 </div>`;
}
function durationCard(a: Arrivals) {
  const n = a.arctic;
  const { rows, confirmed, provisional } = duration;
  const stamp = (day: string) =>
    new Date(day + "T00:00:00Z").toLocaleDateString("en-GB", {
      day: "numeric",
      month: "short",
      timeZone: "UTC",
    });
  const demo = rows.find((r) => r.status === "provisional");
  const bar = (label: string, value: number) =>
    `<div class="voy-bar"><span>${label}</span><i><b style="width:${(100 * value) / Math.max(demo!.days!, demo!.usual! + 2)}%"></b></i><strong>${value}d</strong></div>`;
  return `<div id="arctic-status">
 <div class="labrow"><strong>Voyage time</strong><small>2026 · ${confirmed.n}/${rows.length} confirmed</small></div>
 ${
   demo
     ? `<div class="voy-name">${esc(demo.voyage.slice(8))}<small>Provisional</small></div>
 <small>${stamp(demo.day!)} · Sabetta → ${stamp(demo.arrival!)} · ${esc(demo.terminal!.split(", ").at(-1)!)}</small>
 <div class="voy-bars">${bar("Trip", demo.days!)}${bar("Usual", demo.usual!)}</div>
 <div class="labrow"><strong>${demo.alarm ? "Slow alert" : "No alert"} · ${demo.slow ? "slow" : "ordinary"} trip</strong><small>Slow &gt; ${demo.usual! + 2}d</small></div>`
     : ""
 }
 <details><summary>Evidence &amp; method</summary>
 ${demo ? `<p><a href="${demo.source}">Berth date ↗</a> and <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/web/data/yamal-audit.json">departure ↗</a> match by ship. The voyage link is unconfirmed. Local dates may differ by a day.</p><p>Day 7 opening chance ${(100 * demo.probability!).toFixed(1)}% vs ${(100 * demo.normal!).toFixed(1)}% usual. Below usual triggers an alert. Correct calls · Ice ${provisional.correct}/${provisional.n} · Median ${provisional.baseline}/${provisional.n}.</p>` : ""}
 <p>Slow means over two days longer than comparable trips in 2020–24. <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/yamal-duration.md">Rules ↗</a></p>
 <p>Separate berth test · ${audit.filter((r) => r.late !== null).length}/${audit.length} bookings paired. ${a.latest ? "Ice signal saved " + a.latest.saved.slice(0, 10) : "No signal yet"}.</p>
 ${n.calls ? `<p>Live · ${n.detected} detected of ${n.late} late · ${n.falseAlarms} false alarms</p>` : ""}
 </details>
 <div class="voy-prior"><small>2021–24 · Slow trips detected</small><div class="labrow"><strong>88.2% · 15/17</strong><small>22 false alarms</small></div></div>
 </div>`;
}

export function durationStrip() {
  const { rows, confirmed, provisional } = duration;
  const excluded = rows.filter((r) => r.status === "excluded").length;
  const missing = rows.filter((r) => r.status === "missing").length;
  const label = `${confirmed.n} confirmed · ${provisional.n} provisional · ${missing} missing · ${excluded} June exclusions`;
  return `<div id="duration-strip">
 <div class="labrow"><strong>2026 · ${rows.length} voyages</strong><small>${confirmed.slow ? confirmed.detected + "/" + confirmed.slow + " detected" : "Detection unavailable"}</small></div>
 <div class="voy-strip" role="img" aria-label="${label}">${rows.map((r) => `<i class="${r.status}" title="${esc(r.voyage)} · ${r.status}"></i>`).join("")}</div>
 <small>${label}</small>
 <details><summary>Provisional result · ${provisional.n} trip</summary>
 <p>${provisional.slow} slow · ${provisional.falseAlarms} false alarms · Ice ${provisional.correct}/${provisional.n} correct · Seasonal median ${provisional.baseline}/${provisional.n}</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/web/data/yamal-duration.json">All 37 records ↗</a></details></div>`;
}

function eastBoard(a: Arrivals) {
  const feeds = Object.values(a.taiwan.feeds);
  const stale =
    feeds.length !== 4 ||
    feeds.some((f) => f.failed || !f.checked || Date.now() - Date.parse(f.checked) > 12 * 3600000);
  const checked = feeds
    .map((f) => f.checked)
    .filter(Boolean)
    .sort()[0];
  const total = a.east.reduce((n, r) => n + r.ships.length, 0);
  return `<div id="east">
 <div class="labrow"><strong>Sabetta → Asia</strong><small>Jun–Oct 2026</small></div>
 <div class="east-total">${total} <span>eastbound voyages</span></div>
 <small>${audit.filter((r) => r.inSeason).length} in season · ${audit.filter((r) => r.leads.length).length} possible departure matches across all months · <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/web/data/yamal-audit.json">Records ↗</a></small>
 <div id="east-bars">${a.east.map((r, i) => `<button type="button" data-east="${i}" aria-pressed="${i === a.east.length - 1}" aria-controls="east-list" aria-label="${r.month} · ${r.ships.length} voyages"><span>${r.ships.length}</span><i style="height:${r.ships.length * 7}px"></i>${r.month}</button>`).join("")}</div>
 <div id="east-list" aria-live="polite">${a.east.map((r, i) => `<div ${i === a.east.length - 1 ? "" : "hidden"}><small>${r.ships.map(esc).join(" · ")}</small><a href="${r.url}">Bellona ↗</a></div>`).join("")}</div>
 <div class="labrow tw-head"><strong>Taiwan arrivals</strong><small>${stale ? "Feed delayed" : "Checked"} · ${when(checked)} UTC</small></div>
 ${
   a.taiwan.matches.length
     ? a.taiwan.matches
         .slice()
         .reverse()
         .map(
           (c) =>
             `<div class="entry"><strong>${esc(c.name)} · ${c.port === "TXG" ? "Taichung" : "Kaohsiung area"}</strong><small>IMO ${esc(c.imo)} · ${c.review ? "Conflicting ports" : "Sabetta reported"}<br>First ETA ${when(c.estimates[0]?.time)} · Entry ${when(c.actual?.time)} (UTC+8)</small></div>`,
         )
         .join("")
     : `<p>${stale ? "No saved matches. Check feed status." : "No Sabetta calls recorded yet."}</p>`
 }
 <details><summary>Coverage &amp; sources</summary><p>Bellona counts departures via the Northern Sea Route. Five October shipments around Africa are excluded. June falls outside the test. Ship and month alone cannot confirm an arrival. <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/yamal-2026.md">Berth audit ↗</a></p>
 <p>Taiwan International Ports Corporation · <a href="https://data.gov.tw/en/datasets/8157">Kaohsiung &amp; Yung An</a> and <a href="https://data.gov.tw/dataset/20684">Taichung</a>. Every six hours we check port estimates and actual entries for LNG vessels listing Sabetta as the previous port. Cargo and route need verification.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/asia-watch.md">Matching rules ↗</a></details></div>`;
}
function examples() {
  return `<div id="examples">
 <div class="labrow"><strong>Reported Yamal arrivals</strong><small>Selected voyages · In-transit estimates</small></div>
 <div class="ea-row"><span>Ship</span><span>ETA</span><span>Arrival</span></div>
 <div class="ea-row"><span>Vladimir Rusanov<small>Jiangsu · 2018</small></span><span>—</span><a href="https://www.mol.co.jp/en/pr/2018/18048.html">17 Jul ↗</a></div>
 <div class="ea-row"><span>Christophe de Margerie<small>Jiangsu · 2020</small></span><a href="https://www.spglobal.com/energy/en/news-research/latest-news/natural-gas/060220-yamal-lng-cargo-completes-ice-covered-transit-of-northern-sea-route-novatek">10 Jun ↗</a><a href="https://www.thebarentsobserver.com/industry-and-energy/arctic-shipments-to-asia-grow-as-lng-carriers-shuttle-to-eastern-markets/137958">9 Jun ↗</a></div>
 <div class="ea-row"><span>Vladimir Rusanov<small>Tokyo Bay · 2020</small></span><span>—</span><a href="https://www.mol.co.jp/en/pr/2020/20038.html">23 Jul ↗</a></div>
 <small>No original berth bookings verified for these trips.</small></div>`;
}
export function board(a: Arrivals) {
  const feeds = Object.values(a.sources),
    stale = feeds.some((f) => f.failed || !f.checked || Date.now() - Date.parse(f.checked) > 12 * 3600000);
  const checked = feeds
    .map((f) => f.checked)
    .filter(Boolean)
    .sort()[0];
  const waiting = a.calls.filter((c) => c.status === "waiting").length;
  const europe = `<div id="calls-panel">
 <div class="labrow"><strong>European LNG arrivals</strong><small class="${stale ? "warning" : ""}">${stale ? "Check feeds" : "Updated"} · ${when(checked)} UTC</small></div>
 <div class="totals"><div>${waiting}<small>Expected</small></div><div>${a.arrived}<small>Arrived</small></div><div>${a.missing}<small>Unconfirmed</small></div></div>
 <div class="callhead"><span>Vessel</span><span>First ETA</span><span>Actual</span><span>Offset</span></div>
 ${a.calls.map(row).join("") || "<p>No calls recorded yet</p>"}
 <details id="port-source"><summary>Port clocks · Sources</summary>
 <p>First observed estimate versus arrival. Port estimates can change. Times use each port’s clock. All pending and the last 12 closed records are shown. Expand a vessel for revisions.</p>
 <p><a href="https://swing.nantes.port.fr/fr/liste/128/arrivees">Nantes–Saint-Nazaire</a> · Anchorage and separate berth time. <a href="https://vts.mhpa.co.uk/">Milford Haven</a> · Port arrival. Six-hour checks can miss calls. Research only, never for commercial use or planning.</p></details></div>`;
  return `${monitoring(a.watch)}${durationCard(a)}
 <details class="extra"><summary>2026 voyages &amp; Taiwan watch</summary>${eastBoard(a)}${examples()}</details><details id="europe"><summary>European arrivals · ${waiting} expected</summary>${europe}</details>`;
}
export function bindViews(root: HTMLElement) {
  const months = root.querySelectorAll<HTMLButtonElement>("[data-east]");
  months.forEach(
    (b, i) =>
      (b.onclick = () => {
        months.forEach((m, j) => m.setAttribute("aria-pressed", String(i === j)));
        root.querySelectorAll<HTMLElement>("#east-list>div").forEach((x, j) => (x.hidden = i !== j));
      }),
  );
  const views = root.querySelectorAll<HTMLElement>("[data-view]");
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-open]");
  buttons.forEach(
    (b) =>
      (b.onclick = () => {
        views.forEach((v) => (v.hidden = v.dataset.view !== b.dataset.open));
        buttons.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      }),
  );
}
