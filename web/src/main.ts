import "@fontsource-variable/encode-sans/standard.css";
import "./style.css";
import { prices, type PriceRow } from "./charts/prices";
import { record } from "./charts/record";
import { loadAll, type IssueName, type SavedForecast, type SiteData } from "./data";
import { byId, describeChart, el, table } from "./dom";
import { startExplorer } from "./explorer";
import { dayAndMonth, days, dollars, fullDate, roughDollars } from "./format";
import { currentForecast, headline, ISSUE_LABEL, priceWords, recordWords, subline } from "./words";

const paragraphs = (texts: string[]): HTMLElement[] => texts.map((text) => el("p", {}, text));

function drawPrices(site: SiteData): void {
  const forecast = currentForecast(site);
  const rows: PriceRow[] = [
    { label: "Going by the last 20 years", price: site.prices.burn },
    { label: "Counting the warming trend", price: site.prices.warming },
    ...(forecast ? [{ label: `Going by the ${ISSUE_LABEL[forecast.issue]} forecast`, price: forecast.price }] : []),
  ];
  const box = byId("prices");
  const label = rows
    .map((r) => `${r.label}: ${roughDollars(r.price.expected)}, range ${roughDollars(r.price.low)} to ${roughDollars(r.price.high)}`)
    .join(". ");
  box.replaceChildren(describeChart(prices(rows, box.clientWidth), label));
}

function drawRecord(site: SiteData): void {
  const issue = document.querySelector<HTMLInputElement>("input[name=issue]:checked")!.value as IssueName;
  const { skill, years } = site.tests[issue];
  byId("record-words").replaceChildren(...paragraphs(recordWords(issue, skill, site.luck[issue])));
  const box = byId("record");
  const label = `Open days each year from ${years[0]!.year} to ${years.at(-1)!.year}, next to what the trend line and the ice forecast said beforehand.`;
  box.replaceChildren(
    describeChart(record(years, site.contract.strikeDays, box.clientWidth), label),
    recordLegend(),
  );
}

function recordLegend(): HTMLElement {
  const item = (kind: string, text: string) => el("li", {}, el("i", { class: kind }), text);
  return el("ul", { class: "legend" }, item("dot", "What happened"), item("ridge", "Ice forecast"), item("trend", "Trend line"));
}

function savedRow(f: SavedForecast): string[] {
  const result = f.score
    ? [`${f.score.openDays}${f.score.final ? "" : " so far"}`, days(Math.abs(Math.round(f.score.miss))), dollars(f.score.payout)]
    : ["Waiting", "", ""];
  return [`${f.year}, ${ISSUE_LABEL[f.issue]}`, String(Math.round(f.days)), String(Math.round(f.trend)), roughDollars(f.price.expected), ...result];
}

function showSaved(site: SiteData): void {
  const promise = "Each forecast is saved once and never edited. It is scored in November, when the season is over.";
  const content = site.saved.length
    ? table(["Made for", "Forecast days", "Trend line", "Price", "Days open", "Missed by", "Contract pays"], site.saved.map(savedRow))
    : el("p", { class: "empty" }, `None yet. The first is due on June 1, ${site.next.year}, and the second on July 1.`);
  byId("saved").replaceChildren(el("p", {}, promise), content);
}

function showTable(site: SiteData): void {
  const rows = [...site.seasons].reverse().map((s) => {
    const first = s.spells[0]?.[0];
    const last = s.spells.at(-1)?.[1];
    const never = s.complete ? "Never" : "Not yet";
    const lastCell = last ? (s.complete ? dayAndMonth(last) : "Season not over") : "";
    return [String(s.year), String(s.openDays), first ? dayAndMonth(first) : never, lastCell];
  });
  byId("table").replaceChildren(table(["Year", "Days open", "First open day", "Last open day"], rows));
}

async function start(): Promise<void> {
  const { site, maps } = await loadAll();
  byId("headline").textContent = headline(site);
  byId("subline").textContent = subline(site);
  byId("price-words").replaceChildren(...paragraphs(priceWords(site)));
  byId("updated").textContent = `Ice data through ${fullDate(site.dataThrough)}. Updated every week.`;
  showSaved(site);
  showTable(site);

  const explorer = startExplorer(site, maps);
  document.querySelectorAll("input[name=issue]").forEach((input) => input.addEventListener("change", () => drawRecord(site)));

  // Runs once at the start, then on every width change. A page in a hidden tab has no width yet.
  let drawnWidth = 0;
  new ResizeObserver(([entry]) => {
    const width = Math.round(entry?.contentRect.width ?? 0);
    if (width === 0 || width === drawnWidth) return;
    drawnWidth = width;
    explorer.draw();
    drawPrices(site);
    drawRecord(site);
  }).observe(document.querySelector("main")!);
}

start().catch((error: unknown) => {
  console.error(error);
  byId("headline").textContent = "The ice data did not load.";
  byId("subline").textContent = "Reload the page to try again.";
});
