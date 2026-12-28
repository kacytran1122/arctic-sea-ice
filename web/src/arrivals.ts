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
export type Arrivals = {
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
 <details><summary>Coverage &amp; sources</summary><p>Bellona counts departures via the Northern Sea Route. Five October shipments around Africa are excluded. The chart is historical.</p>
 <p>Taiwan International Ports Corporation · <a href="https://data.gov.tw/en/datasets/8157">Kaohsiung &amp; Yung An</a> and <a href="https://data.gov.tw/dataset/20684">Taichung</a>. Every six hours we check port estimates and actual entries for LNG vessels listing Sabetta as the previous port. Cargo and route need verification. No live China, Japan or Korea feed.</p>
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
  const n = a.arctic;
  const europe = `<div id="calls-panel">
 <div class="labrow"><strong>European LNG arrivals</strong><small class="${stale ? "warning" : ""}">${stale ? "Check feeds" : "Updated"} · ${when(checked)} UTC</small></div>
 <div class="totals"><div>${waiting}<small>Expected</small></div><div>${a.arrived}<small>Arrived</small></div><div>${a.missing}<small>Unconfirmed</small></div></div>
 <div class="callhead"><span>Vessel</span><span>First ETA</span><span>Actual</span><span>Offset</span></div>
 ${a.calls.map(row).join("") || "<p>No calls recorded yet</p>"}
 <details id="port-source"><summary>Port clocks · Sources</summary>
 <p>First observed estimate versus arrival. Port estimates can change. Times use each port’s clock. All pending and the last 12 closed records are shown. Expand a vessel for revisions.</p>
 <p><a href="https://swing.nantes.port.fr/fr/liste/128/arrivees">Nantes–Saint-Nazaire</a> · Anchorage and separate berth time. <a href="https://vts.mhpa.co.uk/">Milford Haven</a> · Port arrival. Six-hour checks can miss calls. Research only, never for commercial use or planning.</p></details></div>`;
  return `${eastBoard(a)}<div id="arctic-status"><div class="labrow"><strong>Ice test</strong><small>${n.calls ? n.calls + " verified" : "Awaiting verified bookings"}</small></div>
 <div class="prior-rate">88.2% <span>15 of 17 slow trips</span></div>
 <small>Historical detection · 2021–24</small>
 <p>Live score requires original bookings and actual berth times.</p>
 <div class="season" aria-label="Eligible months July through November">${"JFMAMJJASOND"
   .split("")
   .map((x, i) => `<span class="${i >= 6 && i <= 10 ? "inseason" : ""}">${x}</span>`)
   .join("")}</div>
 <small>${a.latest ? "Ice signal saved " + a.latest.saved.slice(0, 10) : "No signal yet"} · Jul–Nov departures</small>
 ${n.calls ? `<p>Detected ${n.detected}/${n.late} late arrivals · ${n.falseAlarms} false alarms in ${n.calls - n.late} on-time trips</p>` : ""}
 <details><summary>How we score delays</summary><p>88.2% refers to unusually long voyages in 2021–24. A booked delay requires an arrival more than 48 hours after the original scheduled berth time and an ice prediction saved before departure. <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/live-arrivals.md">Rules ↗</a></p></details></div>
 ${examples()}<details id="europe"><summary>European arrivals · ${waiting} expected</summary>${europe}</details>`;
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
