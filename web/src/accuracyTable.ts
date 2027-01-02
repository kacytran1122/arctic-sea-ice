import { gain, position, SCALE, share, signed, type Count } from "./accuracy";
import "./accuracyTable.css";

export type AccuracyRow = Count & {
  label: string;
  /** Null where the luck test does not apply, such as a single year. */
  p: number | null;
};

const count = (n: number) => n.toLocaleString("en-US");
export const percent = (hits: number, n: number): string => share(hits, n).toFixed(1) + "%";
export const tone = (n: number): string => (n > 0 ? "ac-up" : n < 0 ? "ac-down" : "ac-flat");

function track(c: Count): string {
  const season = position(share(c.base, c.n));
  const ice = position(share(c.ice, c.n));
  return `<div class="ac-track" title="Without ice ${percent(c.base, c.n)}, with ice ${percent(c.ice, c.n)}">
 <span class="ac-gap" style="left:${Math.min(season, ice)}%;width:${Math.abs(season - ice)}%"></span>
 <i class="ac-season" style="left:${season}%"></i><i class="ac-ice" style="left:${ice}%"></i></div>`;
}

/* Phones lay the rows out as a grid, which drops table meaning in some browsers. The roles keep it. */
export function accuracyRows(rows: readonly AccuracyRow[]): string {
  return rows
    .map((r) => {
      const extra = r.ice - r.base;
      return `<tr role="row"><th role="rowheader" scope="row">${r.label}<small>${count(r.n)} forecasts</small></th>
 <td class="ac-cell" aria-hidden="true">${track(r)}</td>
 <td role="cell" data-label="Without ice">${percent(r.base, r.n)}<small>${count(r.base)} right</small></td>
 <td role="cell" data-label="With ice">${percent(r.ice, r.n)}<small>${count(r.ice)} right</small></td>
 <td role="cell" data-label="Change" class="${tone(extra)}">${signed(gain(r), 1)}<small>${signed(extra)} call${Math.abs(extra) === 1 ? "" : "s"}</small></td>
 <td role="cell" data-label="p value">${r.p === null ? "—" : r.p.toFixed(3)}</td></tr>`;
    })
    .join("");
}

/** Accuracy with and without ice, on one scale with the coin flip marked. */
export function accuracyTable(titleId: string, rows: readonly AccuracyRow[]): string {
  const ticks = SCALE.ticks
    .filter((t) => t !== SCALE.coin)
    .map((t) => `<span style="left:${position(t)}%">${t}%</span>`)
    .join("");
  const heading = (text: string) => `<th role="columnheader" scope="col">${text}</th>`;
  return `<p class="ac-key"><span><i class="ac-season"></i>Without ice</span><span><i class="ac-ice"></i>With ice</span></p>
 <table class="ac-table" role="table" aria-labelledby="${titleId}">
 <thead role="rowgroup"><tr role="row">${heading("Forecast ahead")}
 <th class="ac-cell" aria-hidden="true"><div class="ac-track ac-axis">
 <b style="left:${position(SCALE.coin)}%">Coin flip 50%</b>${ticks}</div></th>
 ${["Without ice", "With ice", "Change, points", "p value"].map(heading).join("")}</tr></thead>
 <tbody role="rowgroup">${accuracyRows(rows)}</tbody></table>`;
}
