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
export function impact(data: Impact) {
  return `<div id="imp">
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
</div><div id="i-detail"></div></div>
<details><summary>Investor review &amp; methods</summary>
<p>Only Europe minus US improved, by one call. None of the four primary tests cleared the 5% threshold after correcting for multiple tests. The two-summer cost check is descriptive. These retrospective results do not establish a trading edge.</p>
<p><a href="https://doi.org/10.5281/zenodo.19571058">LNG-T3</a> · Slow means over two days longer than the median of at least three prior-year Yamal trips to the same country within 31 seasonal days. No scheduled arrival times. We held out ${data.duration.skipped} trips with insufficient history. Three scored durations of zero or one day are implausible. Treat this as a data-quality warning.</p>
<p><a href="https://www.gecf.org/Publications-Data/Monthly-Gas-Market-Report">GECF</a> · Global steam LNG spot hire and a modelled one-way Northwest Europe to Northeast Asia shipping cost. Neither is an Arctic tanker invoice. Spreads use the difference between <a href="https://fred.stlouisfed.org/series/PNGASJPUSDM">Asian LNG</a>, <a href="https://fred.stlouisfed.org/series/PNGASEUUSDM">EU gas</a> or <a href="https://fred.stlouisfed.org/series/PNGASUSUSDM">US gas</a> monthly benchmarks in USD/MMBtu.</p>
<p>The seven-day Ice trend forecast is compared with normal opening conditions. Market tests call August–October changes versus the prior month. Their baseline uses the same month's direction in up to five previous years. The voyage baseline always predicts ordinary duration.</p>
<a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/ice-impact.md">Locked rules ↗</a> · <a href="/ice-impact.json">Data ↗</a></details></div>`;
}
export function bindImpact(root: HTMLElement, data: Impact) {
  const panel = root.querySelector<HTMLElement>("#i-detail")!;
  const buttons = root.querySelectorAll<HTMLButtonElement>("[data-impact]");
  function render(k: Key) {
    const test = data[k],
      n = test.rows.length;
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.impact === k)));
    const voyage = k === "duration";
    const note = voyage
      ? `${test.detected}/${test.slow} slow trips detected · ${test.falseAlarms} false alarms`
      : k === "charter"
        ? "Global steam LNG spot hire · USD/day"
        : k === "cost"
          ? "NW Europe → NE Asia · Modelled only"
          : "Monthly price difference · USD/MMBtu";
    panel.innerHTML = `<div class="labrow"><strong>${labels[k]}</strong><small>${test.years[0]}–${test.years.at(-1)}</small></div>
 <small>Correct · Ice ${test.hits}/${n} · ${voyage ? "Always usual" : "Seasonality"} ${test.base}/${n}</small>
 <div class="i-cells">${test.rows.map((r, i) => `<button type="button" data-icell="${i}" class="${r.ice === r.actual ? "i-hit" : "i-miss"}" aria-label="${r.day} ${r.country ?? ""} · ${r.ice === r.actual ? "correct" : "miss"} · ${i + 1}">${r.ice === r.actual ? "✓" : "×"}</button>`).join("")}</div>
 <small>${note}</small>
 <div id="i-read" aria-live="polite"></div>
 ${voyage ? "<small class='im'>No booked ETAs · 3 implausible trip times</small>" : ""}`;
    const cells = panel.querySelectorAll<HTMLButtonElement>("[data-icell]");
    function choose(i: number) {
      cells.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
      const r = test.rows[i]!;
      const day = new Date((voyage ? r.day : r.day + "-01") + "T00:00:00Z").toLocaleDateString("en-GB", {
        timeZone: "UTC",
        day: voyage ? "numeric" : undefined,
        month: "short",
        year: "numeric",
      });
      const info = voyage
        ? `${r.country} · ${r.days} days vs usual ${r.usual}${r.days! <= 1 ? " · suspect" : ""}`
        : r.levels
          ? r.levels.map((x) => x.toFixed(2)).join(" → ")
          : "";
      const read = panel.querySelector<HTMLElement>("#i-read")!;
      read.textContent = `${day} · Ice ${directions(r.ice, k)} · Actual ${directions(r.actual, k)}`;
      if (info) {
        const line = document.createElement("small");
        line.textContent = info;
        read.append(line);
      }
    }
    cells.forEach((b, i) => {
      b.onclick = b.onfocus = () => choose(i);
    });
    choose(n - 1);
  }
  buttons.forEach((b) => (b.onclick = () => render(b.dataset.impact as Key)));
  render("duration");
}
