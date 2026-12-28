import { bindVisits, portVisits, visitFor, gaspeil } from "./port-visits";
import ais from "../data/ais-screen.json";
import mapURL from "./aeolus.svg";
import delivery from "../data/yamal-delivery.json";
import supplement from "../data/ais-supplement.json";
import archive from "../data/yamal-audit.json";
import replay from "../data/yamal-duration.json";
const repo = "https://github.com/kacytran1122/arctic-sea-ice/blob/main/";
const months = ["Jun", "Jul", "Aug", "Sep", "Oct"];
const day = (s: string) =>
  new Date(s.slice(0, 10) + "T00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
const log = replay.rows.map((r, index) => {
  const a = archive.find((x) => x.voyage === r.voyage)!;
  const extra = supplement.find((x) => x.voyage === r.voyage);
  const dates = extra ? [extra.departure] : a.leads.map((l) => l.departed).sort();
  const kind =
    r.status === "excluded"
      ? "outside"
      : r.status !== "missing"
        ? r.status
        : extra?.delivery
          ? "cargo"
          : dates.length
            ? "lead"
            : "gap";
  return {
    r,
    index,
    extra,
    dates,
    kind,
    month: Number(r.voyage.slice(5, 7)) - 6,
    name: r.voyage.slice(8),
    imo:
      extra?.imo ??
      a.leads[0]?.imo ??
      Object.entries(ais.ships).find(([, name]) => name === r.voyage.slice(8).toUpperCase())?.[0],
  };
});
const names: Record<string, string> = {
  outside: "June excluded",
  provisional: "Provisional",
  confirmed: "Confirmed",
  cargo: "Delivery",
  lead: "Departure only",
  gap: "Dates missing",
  noHistory: "No baseline",
};
const start = Math.max(
  0,
  log.findIndex((x) => x.kind === "cargo"),
);
const { score } = delivery;
const policy = repo + "docs/yamal-delivery.md";
export function deliverySummary() {
  return `<div class="delivery-line"><div><span>2026 · Trips missing arrival dates</span><h3>We matched ${delivery.matches.length} of ${delivery.eligible} deliveries.</h3></div><div><strong>${score.falseAlarms}</strong> false alarm${score.falseAlarms === 1 ? "" : "s"}</div><div><strong>${delivery.unmatched.length}</strong> still unknown</div></div>`;
}
function featured() {
  const { name, extra: e, imo, r } = log[start]!;
  const t = delivery.matches.find((v) => v.voyage === r.voyage)!;
  const cutoff = t.usual + 2;
  const place = (label: string, port: string, date: string, link: string) =>
    `<a href="${link}"><span>${label} · ${day(date)}</span>${port} ↗</a>`;
  return `<article class="expedition">
<div class="route-figure">
<div class="sea-chart"><img src="${mapURL}" alt="Aeolus at three reported ports, Sabetta, Yeosu and Yuedong"><span>Reported ports · No AIS track</span></div>
<div class="port-track">${place("Left", "Sabetta", t.day, e!.source)}${place("Call", e!.via!, e!.call!, e!.source)}${place("Delivered", e!.terminal!, t.delivery, e!.cargo!)}</div>
</div>
<div class="dispatch">
<div class="kicker">Delivery test &nbsp; / &nbsp; IMO ${imo}</div>
<h3>${name} delivered in ${t.days} days.</h3>
<p>The ice model flagged a slow trip. The cutoff was ${cutoff} days. <strong>False alarm.</strong></p>
<div class="distance" role="img" aria-label="Delivery ${t.days} days. Historical arrival median ${t.usual}. Slow above ${cutoff} days.">
<div class="gauge"><span style="width:${(100 * t.days) / 28}%">${t.days}d</span><em style="left:${(100 * t.usual) / 28}%"></em><em class="cut" style="left:${(100 * cutoff) / 28}%"></em></div>
<div class="gauge-notes"><span>Arrival median ${t.usual}d</span><span>Slow &gt; ${cutoff}d</span></div>
</div>
<details><summary>Why the alert?</summary>
<p>The model put the chance of open water in seven days at ${(100 * t.probability).toFixed(2)}%, below the usual ${(100 * t.normal).toFixed(2)}%. That triggered the alert.</p>
<p>We compared the delivery date with arrival times for China in 2020–24. Delivery can include time spent waiting or unloading. The actual berth arrival is unknown.</p>
<a href="${policy}">Test rules ↗</a> · <a href="https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/">Natural Earth ↗</a></details>
</div></article>
`;
}
function entry(i: number) {
  const { name, month, dates, extra: e, imo, r, kind } = log[i]!;
  const link = e?.source ?? repo + "web/data/yamal-audit.json";
  const visit = visitFor(r.voyage);
  const satellite =
    imo && Object.hasOwn(ais.ships, imo) && !visit
      ? ` · <a href="${gaspeil(imo)}">Satellite visits ↗</a>`
      : "";
  const end = visit?.visit ?? e?.delivery ?? r.arrival;
  const info = visit
    ? visit.port + " · Port visit only. Terminal arrival unknown."
    : kind === "outside"
      ? "June falls outside the July–November test."
      : kind === "provisional"
        ? `Possible Yangkou arrival · ${r.days} days vs ${r.usual} usual. The cargo link is unconfirmed.`
        : kind === "cargo"
          ? `Yuedong · ${delivery.matches.find((x) => x.voyage === r.voyage)!.days} days to delivery. Terminal arrival unknown.`
          : dates.length > 1
            ? "Multiple departures. We can’t tell which one carried this cargo."
            : dates.length
              ? "Departure candidate only. No linked arrival or delivery."
              : "No linked departure or delivery.";
  return `<details class="record"><summary><span>${months[month]}</span><strong>${name}</strong><span>${dates.map(day).join(" / ") || "—"}</span><span class="${kind}">${end ? day(end) + " · " : ""}${visit ? "Port visit" : names[kind]}</span></summary>
<div>${info} <a href="${link}">${imo ? "IMO " + imo : "Record"} ↗</a>${end ? ` · <a href="${visit ? gaspeil(visit.imo) : (e?.cargo ?? r.source)}">Source ↗</a>` : ""}${satellite}</div></details>`;
}
export function logbook() {
  return `${portVisits()}
<details class="prior-cargo"><summary>Aeolus · Separate delivery test · False alarm</summary>${featured()}</details>
<details class="register"><summary>Shipment register · ${log.length} voyages</summary>
<p>2 June exclusions · 1 provisional arrival · 1 delivery · 33 without either. Of those 33, 18 have departure leads and 2 match port visits.</p>
<div class="filter-row"><input type="search" aria-label="Find ship or IMO" placeholder="Ship name or IMO" /><select aria-label="Departure month"><option value="">All months</option>${months.map((m) => `<option>${m}</option>`).join("")}</select><output aria-live="polite">${log.length} voyages</output></div>
<div class="record-head"><span>Month</span><span>Vessel</span><span>Departure leads</span><span>Evidence</span></div>
${log.map((x) => entry(x.index)).join("")}</details>
<div class="old-study"><div><div class="kicker">2021–24 · 59 arrivals</div><h3>The model caught 15 of 17 slow trips.</h3><p>It also flagged 22 of 42 ordinary trips. Overall, ice got 35 right. The seasonal median got 42.</p></div>
<div class="rates">${[
    ["Detected", 15, 17],
    ["False alarms", 22, 42],
  ]
    .map(
      ([title, v, n]) =>
        `<div><span>${title}</span><div aria-hidden="true">${Array.from({ length: Number(n) }, (_, j) => `<em class="${j < Number(v) ? "ink" : ""}"></em>`).join("")}</div><strong>${((100 * Number(v)) / Number(n)).toFixed(1)}%</strong></div>`,
    )
    .join("")}</div></div>`;
}
export function bindLog(root: HTMLElement) {
  bindVisits(root);
  const input = root.querySelector<HTMLInputElement>(".register input")!;
  const select = root.querySelector<HTMLSelectElement>(".register select")!;
  const rows = root.querySelectorAll<HTMLDetailsElement>(".register .record");
  function filter() {
    let count = 0;
    rows.forEach((row, i) => {
      const x = log[i]!;
      row.hidden =
        !!(select.value && months[x.month] !== select.value) ||
        !(x.name + " " + (x.imo ?? "")).toLowerCase().includes(input.value.toLowerCase().trim());
      if (!row.hidden) count++;
    });
    root.querySelector(".register output")!.textContent = count
      ? count + " voyage" + (count === 1 ? "" : "s")
      : "No matches";
  }
  input.oninput = filter;
  select.onchange = filter;
}
