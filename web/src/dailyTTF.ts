import results from "../data/daily-ttf.json";
import { CUTOFF, HORIZONS, signed, verdict, yearlyExtra, type Result } from "./accuracy";
import { accuracyRows, accuracyTable, tone, type AccuracyRow } from "./accuracyTable";
import { liveCalls, type Status } from "./liveCalls";
import { answer } from "./viewHead";
import "./dailyTTF.css";

const HOUR = 3_600_000;
const ALL = "all";
const YEARS = Object.keys(results["1"].years);
const PERIOD = `${YEARS[0]}–${YEARS.at(-1)}`;
const repo = "https://github.com/kacytran1122/arctic-sea-ice/blob/main/";

const study = (h: (typeof HORIZONS)[number]): Result => results[h];
const ahead = (h: string) => `${h} trading day${h === "1" ? "" : "s"}`;

function rows(year: string): AccuracyRow[] {
  return HORIZONS.map((h) => {
    const r = study(h);
    const scores = year === ALL ? r : r.years[year]!;
    return { ...scores, label: ahead(h), p: year === ALL ? r.p : null };
  });
}

function yearTable(): string {
  const all = HORIZONS.map((h) => ({ h, years: yearlyExtra(study(h)) }));
  const most = Math.max(...all.flatMap((r) => r.years.map((y) => Math.abs(y.extra))));
  const cell = ({ year, extra }: { year: string; extra: number }) =>
    `<td data-year="${year}" class="${tone(extra)}"><span aria-hidden="true"><i style="height:${(50 * Math.abs(extra)) / most}%"></i></span>${signed(extra)}</td>`;
  return `<table class="yr-table" aria-labelledby="yr-title"><thead><tr><th scope="col">Ahead</th>${YEARS.map((y) => `<th scope="col" data-year="${y}">${y}</th>`).join("")}</tr></thead>
 <tbody>${all.map((r) => `<tr><th scope="row">${ahead(r.h).replace("trading ", "")}</th>${r.years.map(cell).join("")}</tr>`).join("")}</tbody></table>`;
}

const method = () => `<details><summary>How we score</summary>
 <p>Each forecast compares the next 1, 3, 7 or 14 trading sessions with the starting Dutch TTF futures close. Up means strictly higher. The daily series can change contracts.</p>
 <p>Both models learn from settled outcomes. The seasonal model uses time of year and weekday. The second adds the fraction of the Sabetta–Bering corridor covered by ice seven days earlier. Archived prices and operational ice charts can contain revisions.</p>
 <p>Training starts in October 2017. Replay ends 28 December 2026. Change is the difference in percentage points. Overlapping forecasts share market moves. No horizon passed the four-test threshold. Annual paired p values in horizon order: ${HORIZONS.map((h) => study(h).p.toFixed(3)).join(", ")}.</p>
 <p>Live directions lock after each available close. Accuracy appears under each direction once outcomes settle. Checks run every six hours. The monthly spot study is separate.</p>
 <p class="method-links"><a href="https://finance.yahoo.com/quote/TTF%3DF/history/">TTF futures</a> <a href="https://nsidc.org/data/g02156/versions/1">IMS ice</a> <a href="${repo}docs/daily-ttf.md">Rules</a> <a href="${repo}data/daily-ttf-replay.json">Replay</a> <a href="/data/daily-ttf.json">Live log</a></p></details>`;

function headline(): string {
  const { title, note } = verdict(HORIZONS.map(study));
  return answer({ verdict: title, note });
}

const page = () => `<div class="view-head">${headline()}</div>
 <section class="ac-block" aria-labelledby="ac-title"><div class="block-head"><h3 id="ac-title">Share of calls that were right</h3>
 <label>Year <select><option value="${ALL}">All, ${PERIOD}</option>${[...YEARS]
   .reverse()
   .map((y) => `<option>${y}</option>`)
   .join("")}</select></label></div>
 ${accuracyTable("ac-title", rows(ALL))}<p class="ac-finding" role="status"></p></section>
 <section class="ac-block" aria-labelledby="yr-title"><h3 id="yr-title">Extra right calls from ice, by year</h3>
 <p>The luck test asks whether these yearly gains are steady. A pass needs p below ${CUTOFF}.</p>
 ${yearTable()}</section>
 <section class="ac-block df-monitor" aria-live="polite">Checking saved calls…</section>${method()}`;

function finding(year: string): string {
  return year === ALL
    ? "These forecasts overlap and share market moves, so the scores are less certain than the counts suggest."
    : `${year} only. Its forecasts overlap, and one year proves little.`;
}

function bindYear(root: HTMLElement): void {
  const select = root.querySelector("select")!;
  const body = root.querySelector(".ac-table tbody")!;
  const note = root.querySelector(".ac-finding")!;
  const show = () => {
    body.innerHTML = accuracyRows(rows(select.value));
    note.textContent = finding(select.value);
    root
      .querySelectorAll<HTMLElement>("[data-year]")
      .forEach((cell) => cell.classList.toggle("is-picked", cell.dataset.year === select.value));
  };
  select.onchange = show;
  show();
}

function bindFrequency(daily: HTMLElement, monthly: HTMLElement): void {
  const buttons = document.querySelectorAll<HTMLButtonElement>("#frequency button");
  buttons.forEach((button, i) => {
    button.onclick = () => {
      daily.hidden = i !== 0;
      monthly.hidden = i === 0;
      buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    };
  });
}

function watchLive(monitor: HTMLElement): void {
  async function poll() {
    try {
      const response = await fetch("/data/daily-ttf.json", { cache: "no-store" });
      if (!response.ok) throw new Error(`Live log returned ${response.status}`);
      monitor.innerHTML = liveCalls((await response.json()) as Status, Date.now());
    } catch (error) {
      console.error(error);
      monitor.textContent = "Live tracker unavailable. Retrying hourly.";
    }
  }
  void poll();
  window.setInterval(() => {
    if (!document.hidden) void poll();
  }, HOUR);
}

export function showDailyTTF(): void {
  const root = document.getElementById("daily-ttf")!;
  root.innerHTML = page();
  bindYear(root);
  bindFrequency(root, document.getElementById("dated")!);
  watchLive(root.querySelector<HTMLElement>(".df-monitor")!);
}
