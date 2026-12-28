import { calendar } from "./charts/calendar";
import { iceMap } from "./charts/map";
import { oddsChart } from "./charts/odds";
import type { IceMap, MapData, SiteData } from "./data";
import { byId, describeChart } from "./dom";
import { describeSeason, fullDate, seasonDate, shortDate } from "./format";
import { bestDay, openOdds } from "./odds";
import { bestDayWords } from "./words";

const PLAY_STEP_MS = 260;
const lowerFirst = (text: string): string => text.charAt(0).toLowerCase() + text.slice(1);

/** The map, the calendar and the year slider, which always show the same year. */
export function startExplorer(site: SiteData, maps: MapData): { draw: () => void } {
  const slider = byId<HTMLInputElement>("year");
  const play = byId<HTMLButtonElement>("play");
  const latest = byId<HTMLButtonElement>("latest");
  const mapYears = Object.keys(maps.years).map(Number);
  const seasons = site.seasons.filter((s) => maps.years[s.year]);
  const odds = openOdds(site.seasons);
  const best = bestDay(odds);
  let year = Math.max(...mapYears);
  let timer: number | undefined;

  slider.min = String(Math.min(...mapYears));
  slider.max = String(year);
  byId("best-day").textContent = bestDayWords(best);

  const showMap = (ice: IceMap, title: string, text: string): void => {
    const box = byId("map");
    const state = ice.path ? "There is a way through." : "Ice blocks the route.";
    box.replaceChildren(describeChart(iceMap(maps, ice, box.clientWidth), `Ice map, ${fullDate(ice.day)}. ${state}`));
    byId("map-title").textContent = title;
    byId("season-text").textContent = text;
  };

  const draw = (): void => {
    const season = seasons.find((s) => s.year === year)!;
    slider.value = String(year);
    slider.setAttribute("aria-valuetext", `${year}. ${describeSeason(season)}`);
    showMap(maps.years[year]!, `September 15, ${year}`, `${year}: ${lowerFirst(describeSeason(season))}`);
    const box = byId("calendar");
    const height = 400;
    const oddsLabel = `Share of the last ${best.summers} summers with an open route, by day. It peaks on ${seasonDate(best.day)} at ${best.open}.`;
    byId("odds").replaceChildren(describeChart(oddsChart(odds, best, box.clientWidth), oddsLabel));
    const chart = calendar(seasons, year, { width: box.clientWidth, height }, pick);
    const label = `Open days each summer, ${slider.min} to ${slider.max}. Every season is in the table under Behind the numbers.`;
    box.replaceChildren(describeChart(chart, label));
  };

  const pick = (next: number): void => {
    if (next === year && !timer) return;
    stop();
    year = next;
    draw();
  };

  const stop = (): void => {
    window.clearInterval(timer);
    timer = undefined;
    play.textContent = "Play all years";
    byId("season-text").setAttribute("aria-live", "polite");
  };

  const start = (): void => {
    year = Math.min(...mapYears);
    draw();
    play.textContent = "Stop";
    byId("season-text").setAttribute("aria-live", "off"); // too fast to read out
    timer = window.setInterval(() => {
      if (year >= Number(slider.max)) return stop();
      year += 1;
      draw();
    }, PLAY_STEP_MS);
  };

  play.addEventListener("click", () => (timer ? stop() : start()));
  slider.addEventListener("input", () => pick(Number(slider.value)));
  const newest = maps.latest;
  latest.hidden = !newest;
  if (newest) {
    latest.textContent = `Show ${shortDate(newest.day)}`;
    latest.addEventListener("click", () => {
      stop();
      const state = newest.path ? "Open water runs the whole way." : "Ice blocks the route.";
      showMap(newest, fullDate(newest.day), state);
    });
  }
  return { draw };
}
