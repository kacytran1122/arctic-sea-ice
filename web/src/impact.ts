import { viewHead } from "./viewHead";
import "./impact.css";
const labels = {
  duration: "Slow voyages",
  charter: "LNG charter",
  asia: "Asia − Europe",
  us: "Europe − US",
  cost: "Route cost*",
};
type Key = keyof typeof labels;
type Row = {
  day: string;
  actual: boolean;
  ice: boolean;
  base: boolean;
  country?: string;
  usual?: number;
  days?: number;
  levels?: number[];
};
type Test = {
  hits: number;
  base: number;
  years: string[];
  rows: Row[];
  adjusted?: number;
  detected?: number;
  slow?: number;
  falseAlarms?: number;
  skipped?: number;
};
export type Impact = Record<Key, Test>;
const rate = (x: number, n: number) => ((100 * x) / n).toFixed(1) + "%";
const directions = (v: boolean, k: Key) =>
  k === "duration" ? (v ? "Slow" : "Usual") : v ? "Higher" : "Flat / lower";
const keys = Object.keys(labels) as Key[];
export type Filter = {
  detected: number;
  falseAlarms: number;
  rows: {
    imo: string;
    arc7: boolean;
    report: string | null;
    thickness: number | null;
    east: number;
    wind: number;
    alert: boolean;
  }[];
};
export type Audit = {
  total: number;
  matched: number;
  tracks: number;
  bookings: number;
  escorts: number;
  rows: { day: string; terminal: string; end: string; track?: { source: string; events: string[][] } }[];
};
function overview(t: Test, a: Audit) {
  const track = a.rows[0]?.track;
  return `<div id="voyages">
 <div class="durationPlot">
 <span>Slow trips detected · <span id="active-model">Ice only</span></span>
 <div id="detected" aria-live="polite">${rate(t.detected!, t.slow!)} <span>${t.detected} of ${t.slow}</span></div>
 <div role="img" aria-label="Duration in days for 59 voyages, orange means slow" class="durationBars">${t.rows.map((r, i) => `<i title="${r.day} · ${r.days} days" style="height:${Math.max(2, (100 * r.days!) / 45)}%" class="${r.actual ? "long" : ""}" data-trip="${i}"></i>`).join("")}</div>
 <footer>59 trips · Duration (days) <span>● Slow</span></footer></div>
 <div class="coverage"><div class="labrow"><strong>Scheduled delays</strong><span>${a.matched ? a.matched + " matched" : "Unscored"}</span></div>
 <div class="counts">${[
   [a.tracks, "Partial track"],
   [a.bookings, "Bookings"],
   [a.escorts, "Verified escorts"],
 ]
   .map(([n, name]) => `<div><b>${n}</b>${name}</div>`)
   .join("")}</div>
 <small>${a.matched} of ${a.total} scheduled arrivals verified</small>
 <details><summary>Voyage evidence</summary>
 ${track ? `<p><a href="${track.source}">Boris Davydov</a> · 6 July 2021</p><div class="milestones">${track.events.map(([ts, event]) => `<span>${ts!.slice(-5)}<br>${event}</span>`).join("")}</div><p>Heavy ice, yet 17 days versus 20 usual. Arrival schedule unknown.</p>` : ""}
 <p><a href="https://arctic-lio.com/the-first-lng-to-the-east-after-the-winter-break/">Sibir escort</a> · 16 June 2022, outside the July–November sample.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/scheduled-delay.md">Evidence rules</a> · <a href="/scheduled-delay.json">Data</a></details></div></div>`;
}
function comparison(t: Test, f: Filter) {
  const bar = (n: number, total: number) =>
    `<span class="voyage-meter"><i style="width:${rate(n, total)}"></i></span>`;
  return `<section id="replay">
 <div class="labrow"><strong>Slow trip alerts</strong><small>&gt;2 days over usual</small></div>
 <div class="voyage-pair"><span>Model</span><span>Detected / 17</span><span>False alarms / 42</span></div>
 ${[t, f]
   .map(
     (
       x,
       i,
     ) => `<button type="button" class="voyage-pair" data-filter="${i}" aria-pressed="${!i}"><b>${i ? "Filtered" : "Ice only"}</b>
 <span>${bar(x.detected!, 17)}${rate(x.detected!, 17)}</span><span>${bar(x.falseAlarms!, 42)}${x.falseAlarms}</span></button>`,
   )
   .join("")}
 <details><summary>4 fewer false alarms · 3 more misses</summary>
 <p>Keep ice only. Detection fell from 15 to 12 of 17. Only 40% of filtered alerts were right. The one extra correct call could be luck (four summers, p = 0.50).</p>
 <p>Slow means over two days longer than usual. No booked ETAs. The filter checks Arc7 class, ice thickness, wind and eastward current near Vilkitsky Strait two days before departure. Revised weather and ocean data. Missing thickness on 22 trips kept alerts unchanged.</p>
 <p>Five departures followed a recent icebreaker report. Individual escorts and actual routes are unknown.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/voyage-alerts.md">Rules &amp; sources</a> · <a href="/voyage-alerts.json">Trip data</a></details></section>`;
}
export function impactHead({ duration: t }: Impact): string {
  return viewHead({
    id: "impact-title",
    kicker: `Yamal to Asia, ${t.years[0]}–${t.years.at(-1)}, ${t.rows.length} trips`,
    question: "Can sea ice predict slow trips?",
    verdict: `Caught ${t.detected} of ${t.slow}. Raised ${t.falseAlarms} false alarms.`,
    note: `Overall, ice got ${t.hits} trips right. Assuming every trip is ordinary got ${t.base}.`,
  });
}
export function impact(data: Impact, filter: Filter | null, audit: Audit | null) {
  return `${audit ? overview(data.duration, audit) : ""}<div id="imp"><div class="labgrid">${filter ? comparison(data.duration, filter) : ""}<div id="i-detail"></div></div>
<details id="price-tests"><summary>Freight &amp; gas accuracy</summary>
<div class="labrow"><span class="caption">Forecast accuracy · 2018–26</span><span class="caption">No reliable advantage</span></div>
<div class="labgrid"><div>
<div class="ir ih"><small>Select a test</small><span></span><small>Base</small><small>Ice</small><small>Net hits</small></div>
${keys
  .map((k) => {
    const r = data[k],
      n = r.rows.length,
      diff = r.hits - r.base;
    return `<button type="button" class="ir" data-impact="${k}"><span>${labels[k]}</span><span class="ir-bars"><i style="width:${rate(r.base, n)}"></i><i style="width:${rate(r.hits, n)}"></i></span><span>${rate(r.base, n)}</span><span>${rate(r.hits, n)}</span><span class="${diff > 0 ? "ip" : "im"}">${diff > 0 ? "+" : ""}${diff}</span></button>`;
  })
  .join("")}
<small>* Modelled freight cost · Base in grey, ice in blue</small>
</div></div></details>
<details><summary>Investor review &amp; methods</summary>
<p>Only Europe minus US improved, by one call. None of the four primary tests cleared the 5% threshold after correcting for multiple tests. The two-summer cost check is descriptive. These retrospective results do not establish a trading edge.</p>
<p><a href="https://doi.org/10.5281/zenodo.19571058">LNG-T3</a> · Slow means over two days longer than the median of at least three prior-year Yamal trips to the same country within 31 seasonal days. No scheduled arrival times. We held out ${data.duration.skipped} trips with insufficient history. Three scored durations of zero or one day are implausible. Treat this as a data-quality warning.</p>
<p><a href="https://www.gecf.org/Publications-Data/Monthly-Gas-Market-Report">GECF</a> · Global steam LNG spot hire and a modelled one-way Northwest Europe to Northeast Asia shipping cost. Neither is an Arctic tanker invoice. Spreads use the difference between <a href="https://fred.stlouisfed.org/series/PNGASJPUSDM">Asian LNG</a>, <a href="https://fred.stlouisfed.org/series/PNGASEUUSDM">EU gas</a> or <a href="https://fred.stlouisfed.org/series/PNGASUSUSDM">US gas</a> monthly benchmarks in USD/MMBtu.</p>
<p>The seven-day Ice trend forecast is compared with normal opening conditions. Market tests call August–October changes versus the prior month. Their baseline uses the same month's direction in up to five previous years. The voyage baseline always predicts ordinary duration.</p>
<a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/ice-impact.md">Locked rules</a> · <a href="/ice-impact.json">Data</a></details></div>`;
}
export function bindImpact(root: HTMLElement, data: Impact, filter: Filter | null, audit: Audit | null) {
  const panel = root.querySelector<HTMLElement>("#i-detail")!;
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-impact]");
  const modes = root.querySelectorAll<HTMLButtonElement>("[data-filter]");
  modes.forEach((button, i) => (button.onclick = () => render("duration", i === 1)));
  function render(k: Key, filtered = false) {
    modes.forEach((b, i) =>
      b.setAttribute("aria-pressed", String(k === "duration" && i === Number(filtered))),
    );
    const test =
        filtered && filter
          ? {
              ...data.duration,
              detected: filter.detected,
              falseAlarms: filter.falseAlarms,
              hits: filter.detected + 42 - filter.falseAlarms,
              rows: data.duration.rows.map((r, i) => ({ ...r, ice: filter.rows[i]!.alert })),
            }
          : data[k],
      n = test.rows.length;
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.impact === k)));
    const voyage = k === "duration";
    const headline = root.querySelector<HTMLElement>("#detected");
    if (headline) {
      const shown = voyage ? test : data.duration;
      root.querySelector("#active-model")!.textContent = filtered ? "Filtered" : "Ice only";
      headline.innerHTML = `${rate(shown.detected!, shown.slow!)} <span>${shown.detected} of ${shown.slow}</span>`;
    }
    const note = voyage
      ? `${test.detected}/${test.slow} slow trips detected · ${test.falseAlarms} false alarms`
      : k === "charter"
        ? "Global steam LNG spot hire · USD/day"
        : k === "cost"
          ? "NW Europe to NE Asia · Modelled only"
          : "Monthly price difference · USD/MMBtu";
    panel.innerHTML = `<div class="labrow"><strong>${labels[k]}</strong><small>${test.years[0]}–${test.years.at(-1)}</small></div>
 <small>Correct · ${filtered ? "Filtered" : "Ice"} ${test.hits}/${n} · ${voyage ? "Always usual" : "Seasonality"} ${test.base}/${n}</small>
 <div class="i-cells">${test.rows.map((r, i) => `<button type="button" data-icell="${i}" class="${r.ice === r.actual ? "i-hit" : "i-miss"}" aria-label="${r.day} ${r.country ?? ""} · ${r.ice === r.actual ? "correct" : "miss"} · ${i + 1}">${r.ice === r.actual ? "✓" : "×"}</button>`).join("")}</div>
 <small>${note}</small>
 <div id="i-read" aria-live="polite"></div>
 ${voyage ? "<small class='im'>3 implausibly short trips</small>" : ""}`;
    const cells = panel.querySelectorAll<HTMLButtonElement>("[data-icell]");
    function choose(i: number) {
      cells.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
      const r = test.rows[i]!;
      root
        .querySelectorAll("[data-trip]")
        .forEach((el, j) => el.classList.toggle("selected", voyage && i === j));
      const day = new Date((voyage ? r.day : r.day + "-01") + "T00:00:00Z").toLocaleDateString("en-GB", {
        timeZone: "UTC",
        day: voyage ? "numeric" : undefined,
        month: "short",
        year: "numeric",
      });
      const info = voyage
        ? `${audit?.rows[i]?.terminal ?? r.country} · ${r.days} days vs usual ${r.usual}${r.days! <= 1 ? " · suspect" : ""}`
        : r.levels
          ? r.levels.map((x) => x.toFixed(2)).join(" to ")
          : "";
      const read = panel.querySelector<HTMLElement>("#i-read")!;
      read.textContent = `${day} · ${filtered ? "Filtered" : "Ice"} ${directions(r.ice, k)} · Actual ${directions(r.actual, k)}`;
      if (info) {
        const line = document.createElement("small");
        line.textContent = info;
        read.append(line);
        if (voyage && filter) {
          const x = filter.rows[i]!;
          const detail = document.createElement("small");
          detail.textContent = `IMO ${x.imo} · ${x.arc7 ? "Arc7" : "Arc7 unverified"} · ${x.report ? "Regional report " + x.report : "Escort unknown"}
Ice ${x.thickness?.toFixed(2) ?? "—"} m · Wind ${x.wind.toFixed(1)} m/s · Current E ${x.east.toFixed(2)} m/s`;
          read.append(detail);
        }
      }
    }
    cells.forEach((b, i) => {
      b.onclick = b.onfocus = () => choose(i);
    });
    choose(voyage ? 0 : n - 1);
  }
  buttons.forEach((b) => (b.onclick = () => render(b.dataset.impact as Key)));
  const prices = root.querySelector<HTMLDetailsElement>("#price-tests")!;
  prices.ontoggle = () => {
    if (!prices.open && !root.querySelector('[data-filter][aria-pressed="true"]')) render("duration");
  };
  render("duration");
}
