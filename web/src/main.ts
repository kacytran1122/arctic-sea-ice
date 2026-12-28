import "@fontsource-variable/encode-sans/standard.css";
import "./style.css";
import { priceLinks } from "./charts/links";
import { prices, type PriceRow } from "./charts/prices";
import { record } from "./charts/record";
import { loadAll, type IssueName, type MapData, type SavedForecast, type SiteData } from "./data";
import { byId, describeChart, el, table } from "./dom";
import { iceEdge } from "./edge";
import { startExplorer } from "./explorer";
import { dayAndMonth, days, dollars, fullDate, roughDollars, utc } from "./format";
import {
  currentForecast,
  effectWords,
  headline,
  ISSUE_LABEL,
  linksTitle,
  linksWords,
  nextSavedWords,
  PRICE_LABEL,
  priceWords,
  recordWords,
  stops,
  subline,
} from "./words";

const paragraphs = (texts: string[]): HTMLElement[] => texts.map((text) => el("p", {}, text));

function showTop(site: SiteData): void {
  const { links } = site.priceTest;
  byId("headline").textContent = headline(links);
  byId("subline").textContent = subline(links);
  byId("stops").replaceChildren(
    ...stops(site).map((s) => el("li", {}, el("strong", {}, s.value), el("span", {}, s.note))),
  );
  byId("links-title").textContent = linksTitle(links);
  byId("links-words").replaceChildren(...paragraphs(linksWords(links)));
  byId("effects").replaceChildren(...links.map((l) => el("li", {}, effectWords(l))));
}

function drawEdge(maps: MapData): void {
  const box = byId("edge");
  const latest = Math.max(...Object.keys(maps.years).map(Number));
  box.replaceChildren(iceEdge(maps, maps.years[latest]!, box.clientWidth));
}

function drawLinks(site: SiteData): void {
  const { links } = site.priceTest;
  const box = byId("links");
  const label = links
    .map((l) => {
      const verdict = l.found ? "a link" : "no link";
      return `${PRICE_LABEL[l.name]}: ${verdict} with the season (${l.link.toFixed(2)}, luck reaches ${l.needed.toFixed(2)}), July 1 forecast ${l.forecast.july.link.toFixed(2)}`;
    })
    .join(". ");
  box.replaceChildren(describeChart(priceLinks(links, box.clientWidth), label));
}

function drawPrices(site: SiteData): void {
  const forecast = currentForecast(site);
  const rows: PriceRow[] = [
    { label: "Last 20 years", price: site.prices.burn },
    { label: "With warming", price: site.prices.warming },
    ...(forecast ? [{ label: `${ISSUE_LABEL[forecast.issue]} forecast`, price: forecast.price }] : []),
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
  if (box.clientWidth === 0) return; // folded away, drawn when it opens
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

const LATE_AFTER_DAYS = 7;

function savedOn(f: SavedForecast): string {
  const late = (utc(f.saved_on).getTime() - utc(f.due).getTime()) / 86_400_000 > LATE_AFTER_DAYS;
  return `${dayAndMonth(f.saved_on)}${late ? " (late)" : ""}`;
}

function savedRow(f: SavedForecast): string[] {
  const result = f.score
    ? [`${f.score.openDays}${f.score.final ? "" : " so far"}`, days(Math.abs(Math.round(f.score.miss))), dollars(f.score.payout)]
    : ["Not scored yet", "", ""];
  return [`${f.year}, ${ISSUE_LABEL[f.issue]}`, savedOn(f), String(Math.round(f.days)), String(Math.round(f.trend)), roughDollars(f.price.expected), ...result];
}

function showSaved(site: SiteData): void {
  byId("saved-next").textContent = nextSavedWords(site);
  byId("saved-section").hidden = site.saved.length === 0;
  const headings = ["Forecast", "Saved on", "Forecast days", "Trend line", "Price", "Days open", "Missed by", "Contract pays"];
  byId("saved").replaceChildren(table("Forecasts and scores", headings, site.saved.map(savedRow)));
}

/** What the back-test said for a year, or blanks for years outside it. */
function forecastCells(site: SiteData, year: number): string[] {
  const june = site.tests.june.years.find((y) => y.year === year);
  const july = site.tests.july.years.find((y) => y.year === year);
  return [june?.trend, june?.ridge, july?.ridge].map((v) => (v === undefined ? "" : String(Math.round(v))));
}

function showTable(site: SiteData): void {
  const rows = [...site.seasons].reverse().map((s) => {
    const first = s.spells[0]?.[0];
    const last = s.spells.at(-1)?.[1];
    const never = s.complete ? "Never" : "Not yet";
    const lastCell = last ? (s.complete ? dayAndMonth(last) : "Season not over") : "";
    return [String(s.year), String(s.openDays), first ? dayAndMonth(first) : never, lastCell, ...forecastCells(site, s.year), String(site.ships.crossings[s.year] ?? "")];
  });
  byId("table").replaceChildren(table("Every season", ["Year", "Days open", "First open day", "Last open day", "Trend line", "June 1", "July 1", "Crossings"], rows));
}

async function start(): Promise<void> {
  const { site, maps } = await loadAll();
  showTop(site);
  byId("price-words").replaceChildren(...paragraphs(priceWords(site)));
  byId("updated").textContent = `Ice data through ${fullDate(site.dataThrough)}.`;
  showSaved(site);
  showTable(site);

  const explorer = startExplorer(site, maps);
  document.querySelectorAll("input[name=issue]").forEach((input) => input.addEventListener("change", () => drawRecord(site)));

  byId("record-details").addEventListener("toggle", () => drawRecord(site));

  // Runs once at the start, then on every width change. A page in a hidden tab has no width yet.
  let drawnWidth = 0;
  new ResizeObserver(([entry]) => {
    const width = Math.round(entry?.contentRect.width ?? 0);
    if (width === 0 || width === drawnWidth) return;
    drawnWidth = width;
    drawEdge(maps);
    drawLinks(site);
    explorer.draw();
    drawPrices(site);
    drawRecord(site);
  }).observe(document.body);
}

start().catch((error: unknown) => {
  console.error(error);
  byId("headline").textContent = "The ice data did not load.";
  byId("subline").textContent = "Reload the page to try again.";
});
