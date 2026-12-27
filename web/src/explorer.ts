import { calendar } from "./charts/calendar";
import { iceMap } from "./charts/map";
import type { IceMap, MapData, SiteData } from "./data";
import { byId, describeChart } from "./dom";
import { describeSeason, fullDate } from "./format";

const PLAY_STEP_MS = 260;

/** The map, the calendar and the year slider, which always show the same year. */
export function startExplorer(site: SiteData, maps: MapData): { draw: () => void } {
  const slider = byId<HTMLInputElement>("year");
  const play = byId<HTMLButtonElement>("play");
  const latest = byId<HTMLButtonElement>("latest");
  const mapYears = Object.keys(maps.years).map(Number);
  const seasons = site.seasons.filter((s) => maps.years[s.year]);
  let year = Math.max(...mapYears);
  let timer: number | undefined;

  slider.min = String(Math.min(...mapYears));
  slider.max = String(year);

  const showMap = (ice: IceMap, title: string, text: string): void => {
    const box = byId("map");
    const state = ice.path ? "There is a way through." : "Ice blocks the route.";
    box.replaceChildren(describeChart(iceMap(maps, ice, box.clientWidth), `Ice map, ${fullDate(ice.day)}. ${state}`));
    byId("explore-title").textContent = title;
    byId("season-text").textContent = text;
  };

  const draw = (): void => {
    const season = seasons.find((s) => s.year === year)!;
    slider.value = String(year);
    slider.setAttribute("aria-valuetext", `${year}. ${describeSeason(season)}`);
    showMap(maps.years[year]!, `The route on September 15, ${year}`, describeSeason(season));
    const box = byId("calendar");
    const height = box.clientWidth < 420 ? 420 : 470;
    const chart = calendar(seasons, year, { width: box.clientWidth, height }, pick);
    const label = `Open days each summer, ${slider.min} to ${slider.max}. The table under Behind the numbers has every year.`;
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
    latest.textContent = `Show ${fullDate(newest.day)}`;
    latest.addEventListener("click", () => {
      stop();
      const state = newest.path ? "Open water runs the whole way." : "Ice blocks the route.";
      showMap(newest, `The route on ${fullDate(newest.day)}`, state);
    });
  }
  return { draw };
}
