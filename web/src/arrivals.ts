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
export function board(a: Arrivals) {
  const feeds = Object.values(a.sources),
    stale = feeds.some((f) => f.failed || !f.checked || Date.now() - Date.parse(f.checked) > 12 * 3600000);
  const checked = feeds
    .map((f) => f.checked)
    .filter(Boolean)
    .sort()[0];
  const waiting = a.calls.filter((c) => c.status === "waiting").length;
  const n = a.arctic;
  return `<div id="calls-panel">
 <div class="labrow"><strong>European LNG arrivals</strong><small class="${stale ? "warning" : ""}">${stale ? "Check feeds" : "Updated"} · ${when(checked)} UTC</small></div>
 <div class="totals"><div>${waiting}<small>Expected</small></div><div>${a.arrived}<small>Arrived</small></div><div>${a.missing}<small>Unconfirmed</small></div></div>
 <div class="callhead"><span>Vessel</span><span>First ETA</span><span>Actual</span><span>Offset</span></div>
 ${a.calls.map(row).join("") || "<p>No calls recorded yet</p>"}
 <details id="port-source"><summary>Port clocks · Sources</summary>
 <p>First observed estimate versus arrival. Port estimates can change. Times use each port’s clock. All pending and the last 12 closed records are shown. Expand a vessel for revisions.</p>
 <p><a href="https://swing.nantes.port.fr/fr/liste/128/arrivees">Nantes–Saint-Nazaire</a> · Anchorage and separate berth time. <a href="https://vts.mhpa.co.uk/">Milford Haven</a> · Port arrival. Six-hour checks can miss calls. Research only, never for commercial use or planning.</p></details></div>
 <div id="arctic-status"><div class="labrow"><strong>Yamal → Asia</strong><small>${n.calls ? n.calls + " verified" : "Awaiting verified bookings"}</small></div>
 <div class="prior-rate">88.2% <span>15 of 17 slow trips</span></div>
 <small>Historical detection · 2021–24</small>
 <p>European ETAs don’t count toward the Arctic test.</p>
 <div class="season" aria-label="Eligible months July through November">${"JFMAMJJASOND"
   .split("")
   .map((x, i) => `<span class="${i >= 6 && i <= 10 ? "inseason" : ""}">${x}</span>`)
   .join("")}</div>
 <small>${a.latest ? "Ice signal saved " + a.latest.saved.slice(0, 10) : "No signal yet"} · Jul–Nov departures</small>
 ${n.calls ? `<p>Detected ${n.detected}/${n.late} late arrivals · ${n.falseAlarms} false alarms in ${n.calls - n.late} on-time trips</p>` : ""}
 <details><summary>How we score delays</summary><p>88.2% refers to unusually long voyages in 2021–24. A booked delay requires an arrival more than 48 hours after the original scheduled berth time and an ice prediction saved before departure. <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/live-arrivals.md">Rules ↗</a></p></details></div>`;
}
export function bindViews(root: HTMLElement) {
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
