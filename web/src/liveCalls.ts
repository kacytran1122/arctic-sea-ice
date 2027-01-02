import { HORIZONS, share } from "./accuracy";

const STALE_AFTER = 36 * 3_600_000;

type Forecast = {
  issued: string;
  chart: string;
  directions: Record<string, { base: boolean; ice: boolean }>;
};
export type Status = {
  checked: string;
  failed: boolean;
  blocked: number;
  calls: Record<string, Forecast>;
  scores: Record<string, Record<string, { actual: boolean; end: string }>>;
};

const day = (stamp: string) =>
  new Date(stamp.slice(0, 10) + "T00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const direction = (up: boolean) =>
  `<span class="call-${up ? "up" : "down"}">${up ? "Up" : "Flat or down"}</span>`;

function feedState(status: Status, now: number): string {
  if (status.failed) return "Feed unavailable";
  if (now - Date.parse(status.checked) > STALE_AFTER) return "Check overdue";
  return status.blocked ? "Price revision under review" : "Checked";
}

/** The latest locked call at each horizon, with a running score once outcomes settle. */
export function liveCalls(status: Status, now: number): string {
  const entries = Object.entries(status.calls).sort(([a], [b]) => a.localeCompare(b));
  const last = entries.at(-1);
  if (!last) return "Waiting for the first completed session.";
  const [close, call] = last;

  const row = (h: string) => {
    const settled = entries.filter(([key]) => status.scores[key]?.[h]);
    const cell = (key: "base" | "ice") => {
      const hits = settled.filter(([k, f]) => f.directions[h]![key] === status.scores[k]![h]!.actual).length;
      const score = settled.length
        ? `<small>${share(hits, settled.length).toFixed(1)}%, ${hits}/${settled.length}</small>`
        : "";
      return `<td>${direction(call.directions[h]![key])}${score}</td>`;
    };
    return `<tr><th scope="row">${h} day${h === "1" ? "" : "s"}</th>${cell("base")}${cell("ice")}<td>${settled.length || "Pending"}</td></tr>`;
  };

  return `<div class="block-head"><h3 id="live-title">Live calls</h3><span>${feedState(status, now)} ${day(status.checked)}</span></div>
 <table class="live-table" aria-labelledby="live-title"><thead><tr><th scope="col">Ahead</th><th scope="col">Without ice</th><th scope="col">With ice</th><th scope="col">Scored</th></tr></thead>
 <tbody>${HORIZONS.map(row).join("")}</tbody></table>
 <p class="block-note">From the TTF close on ${day(close)} and the ice chart for ${day(call.chart)}.</p>`;
}
