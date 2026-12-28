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
    imo: extra?.imo ?? a.leads[0]?.imo,
  };
});
const names: Record<string, string> = {
  outside: "June excluded",
  provisional: "Provisional",
  confirmed: "Confirmed",
  cargo: "Delivery only",
  lead: "Departure lead",
  gap: "Dates missing",
  noHistory: "No baseline",
};
const start = Math.max(
  0,
  log.findIndex((x) => x.kind === "provisional"),
);
function inspect(index: number) {
  const { name, month, dates, extra, imo, r, kind } = log[index]!;
  const link = extra?.source ?? repo + "web/data/yamal-audit.json";
  const trip = r.days != null && r.usual != null;
  const interval = extra?.delivery
    ? (Date.parse(extra.delivery) - Date.parse(extra.departure)) / 86400000
    : null;
  const bar = (label: string, n: number) =>
    `<div class="passbar"><span>${label}</span><em><b style="width:${(100 * n) / Math.max(r.days!, r.usual! + 2)}%"></b></em><strong>${n}d</strong></div>`;
  return `<div class="folio"><span>${months[month]} 2026 ${imo ? " · IMO " + imo : ""}</span><b class="${kind}">${names[kind]}</b></div>
<h3>${name}</h3>
<div class="crossing"><a href="${link}">Sabetta ↗<strong>${dates.map(day).join(" / ") || "—"}</strong></a><span aria-hidden="true"></span>${trip ? `<a href="${r.source}">${r.terminal!.split(", ").at(-1)} ↗<strong>${day(r.arrival!)}</strong></a>` : extra?.delivery ? `<a href="${extra.cargo}">${extra.terminal} delivery ↗<strong>${day(extra.delivery)}</strong></a>` : `<div>Asia terminal<strong>—</strong></div>`}</div>
${
  trip
    ? `<div class="voy-bars">${bar("Trip", r.days!)}${bar("Median", r.usual!)}</div>
<div class="voy-call">${r.alarm ? "Slow alert" : "No alert"} · ${r.slow ? "Slow" : "Ordinary"} trip <span>Slow &gt; ${r.usual! + 2}d</span></div>
<details><summary>Ice signal &amp; evidence</summary><p>Day 7 opening probability ${(r.probability! * 100).toFixed(1)}% vs ${(r.normal! * 100).toFixed(1)}% usual. Both ice and the seasonal median predicted ordinary. Ship and dates align but the link is provisional. Local dates may differ by a day.</p></details>`
    : extra?.delivery
      ? `<p><strong>${interval} days to delivery</strong> · ${extra.via} call ${day(extra.call!)}</p><p>Terminal arrival unknown. Excluded from scoring.</p>`
      : `<p>${kind === "outside" ? "Outside July–November." : dates.length > 1 ? "Multiple possible departures." : dates.length ? "No linked terminal arrival." : "No matched departure or terminal arrival."}</p>`
}
`;
}
export function logbook() {
  const count = (kind: string) => log.filter((v) => v.kind === kind).length;
  const { confirmed } = replay;
  return `<div class="ledger">
<section class="manifest" aria-label="Yamal voyages">
<div class="folio"><span>Northern Sea Route</span><span>Jun — Oct 2026</span></div>
<div class="ledger-title"><h3>Sabetta → Asia</h3><span>${log.length} shipments</span></div>
<div class="fleet">${months
    .map((m, i) => {
      const group = log.filter((x) => x.month === i);
      return `<div><span>${m}</span><div>${group
        .map((x) => {
          const label = x.name + " · " + m + " · " + names[x.kind];
          return `<button class="${x.kind}" type="button" data-voyage="${x.index}" aria-pressed="${x.index === start}" aria-controls="passage-detail" aria-label="${label}" title="${label}"><svg viewBox="0 0 24 30" aria-hidden="true"><path d="M4 3H20V21L12 28 4 21Z"/><path d="${x.kind === "gap" ? "M8 12H16" : x.kind === "cargo" ? "M8 8H16M8 13H16M8 18H16" : x.kind === "provisional" ? "M12 7V14M12 17V20" : "M8 8H16M12 13V21"}" fill="none" stroke="white" stroke-width="1.6"/></svg></button>`;
        })
        .join("")}</div><b>${group.length}</b></div>`;
    })
    .join("")}</div>
<div class="fleet-key">${["gap", "lead", "cargo", "provisional", "outside"].map((k) => `<span class="${k}"><b></b>${count(k)} ${({ gap: "no dates", lead: "departure leads", cargo: "delivery", provisional: "provisional", outside: "excluded" } as Record<string, string>)[k]}</span>`).join("")}</div>
</section>
<section id="passage-detail" aria-label="Selected shipment" aria-live="polite">${inspect(start)}</section>
</div>
<div class="outcome"><div><small>2026 · Confirmed durations</small><strong>${confirmed.n} / ${log.length}</strong><span>${confirmed.slow ? confirmed.detected + "/" + confirmed.slow + " slow trips detected" : `${count("gap") + count("lead") + count("cargo")} durations missing`}</span></div>
<div><small>2021–24 · Slow trips detected</small><strong>88.2%</strong><span>15 of 17 slow trips</span></div>
<div><small>2021–24 · False alarms</small><strong>52.4%</strong><span>22 of 42 ordinary trips</span></div>
<div><small>2021–24 · Correct calls</small><strong>35 / 59</strong><span>Seasonal median 42 / 59</span></div></div>`;
}
export function bindLog(root: HTMLElement) {
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-voyage]");
  buttons.forEach(
    (b, index) =>
      (b.onclick = () => {
        buttons.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        root.querySelector("#passage-detail")!.innerHTML = inspect(index);
      }),
  );
}
