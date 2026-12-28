import { seasonalView } from "./seasonal";
import { byId, el, table } from "./dom";
type Month = { total: number; asia: number };
type Row = {
  measure: string;
  lead: number;
  model: string;
  hits: number;
  up: number;
  correct: boolean[];
  annual: number[];
  adjusted: number;
};
type Study = { monthly: Record<string, Month>; targets: string[]; results: Row[] };
const years = [2020, 2021, 2022, 2023, 2024];
const months = ["Jul", "Aug", "Sep", "Oct"];
const share = (m: Month) => Math.round((100 * m.asia) / m.total) + "%";
function chart(data: Study, asia: boolean) {
  const groups = years.map((year) => {
    const bars = months.map((month, i) => {
      const m = data.monthly[year + "-" + ["07", "08", "09", "10"][i]]!;
      const value = asia ? share(m) : String(m.total);
      const column = el("i");
      column.style.height = (asia ? (100 * m.asia) / m.total : (100 * m.total) / 25) + "%";
      return el(
        "div",
        {
          class: "ship-bar",
          role: "img",
          "aria-label": month + " " + year + " · " + value,
          title: month + " " + year + " · " + value,
        },
        column,
        el("small", {}, month[0]!),
      );
    });
    return el(
      "div",
      { class: "summer" },
      el("div", { class: "bars" }, ...bars),
      el("span", {}, String(year)),
    );
  });
  const axis = el(
    "div",
    { class: "axis" },
    ...(asia ? ["100%", "50%", "0"] : ["25", "", "0"]).map((t) => el("span", {}, t)),
  );
  return el(
    "figure",
    {},
    el(
      "figcaption",
      {},
      asia ? "Asia share · diversion proxy" : "Recorded LNG departures",
      el("span", {}, "Jul – Oct"),
    ),
    el("div", { class: "ship-plot" }, axis, ...groups),
  );
}
function score(r: Row, targets: string[]) {
  const label = r.correct.map((v, i) => targets[i] + (v ? " correct" : " missed")).join(", ");
  const strip = el(
    "div",
    { class: "strip", role: "img", "aria-label": label },
    ...r.correct.map((v, i) =>
      el("i", { class: v ? "hit" : "miss", title: targets[i] + (v ? " correct" : " missed") }),
    ),
  );
  return el("td", {}, el("b", {}, String(r.hits)), strip);
}
export async function showShips() {
  const response = await fetch("/vessels.json");
  if (!response.ok) throw Error("Missing voyages");
  const data: Study = await response.json();
  if (data.results.length !== 16 || Object.keys(data.monthly).length !== 20) throw Error("Incomplete study");
  const controls = document.querySelectorAll<HTMLButtonElement>("#metric button");
  const seasonal = await seasonalView().catch(() => () => {
    byId("ship-title").textContent = "Voyage history";
    byId("season-panel").textContent = "Seasonal data unavailable. Refresh to retry.";
    byId("season-details").hidden = true;
  });
  function draw(metric: string) {
    seasonal(metric);
    const asia = metric === "share";
    const rows = data.results.filter((r) => r.measure === metric);
    const up = rows[0]!.up;
    const baseline = Math.max(up, 15 - up);
    controls.forEach((b) => b.setAttribute("aria-pressed", String(b.value === metric)));
    byId("ship-chart").replaceChildren(chart(data, asia));
    const head = el(
      "thead",
      {},
      el("tr", {}, ...["Ice lead", "Original", "Ice trend"].map((t) => el("th", { scope: "col" }, t))),
    );
    const body = el("tbody");
    for (const lead of [1, 3, 7, 14]) {
      const cells = ["original", "trend"].map((model) =>
        score(
          rows.find((r) => r.lead === lead && r.model === model)!,
          data.targets,
        ),
      );
      body.append(el("tr", {}, el("th", { scope: "row" }, lead === 1 ? "1 day" : lead + " days"), ...cells));
    }
    byId("ship-scores").replaceChildren(
      el(
        "table",
        {},
        el(
          "caption",
          {},
          el("span", {}, "Monthly direction · 15 calls"),
          el("span", {}, "Baseline " + baseline + "/15"),
        ),
        head,
        body,
      ),
    );
    byId("ship-note").textContent = asia
      ? "Destinations only. Actual rerouting is unknown."
      : "Every summer August down · September up · October up";
    byId("ship-audit").replaceChildren(
      table(
        "Annual hits out of three",
        ["Days", "Model", ...years.map(String), "Adjusted p"],
        rows.map((r) => [
          String(r.lead),
          r.model === "original" ? "Original" : "Ice trend",
          ...r.annual.map(String),
          r.adjusted.toFixed(2),
        ]),
      ),
    );
  }
  byId("ship-data").replaceChildren(
    table(
      "Yamal voyages",
      ["Month", "Departures", "Asia", "Share"],
      Object.entries(data.monthly).map(([date, m]) => [date, String(m.total), String(m.asia), share(m)]),
    ),
  );
  draw("share");
  controls.forEach((b) => (b.onclick = () => draw(b.value)));

  byId("ship-body").hidden = false;
}
