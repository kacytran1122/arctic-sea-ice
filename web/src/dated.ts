import route from "../data/route-ttf.json";
import recent from "../data/route-2026-ttf.json";
import calls from "../../data/observatory/route-calls.json";
import checks from "../../data/observatory/route-status.json";
import outcomes from "../../data/observatory/route-results.json";
import original from "../data/dated-ttf.json";
import expanded from "../data/extended-ttf.json";
import { accuracyTable } from "./accuracyTable";
import { answer } from "./viewHead";
import "./dated.css";

const name = (d: string) =>
  new Date(d + "-01T00:00Z").toLocaleDateString("en-GB", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const date = (d: string) =>
  new Date(d + "T00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
type Row = {
  target: string;
  gap?: string;
  actual?: boolean;
  base?: boolean;
  ice?: boolean;
  cutoff: string;
  cover?: number;
  priorCover?: number;
  iceSource?: string;
  iceDate?: string;
  iceMonth?: string;
  priceSource?: string;
  priceDate?: string;
  outcomeSource?: string;
  known?: string;
};
const impact = (r: Row) =>
  r.gap
    ? r.base === undefined
      ? "Gap"
      : "Pending"
    : r.base === r.ice
      ? "Same"
      : r.ice === r.actual
        ? "Helped"
        : "Hurt";
const dir = (up: boolean) => (up ? "Up" : "Flat or down");
const repo = "https://github.com/kacytran1122/arctic-sea-ice/blob/main";
function live() {
  const log = Object.values(calls).sort((a, b) => a.target.localeCompare(b.target));
  const current = log.at(-1)!;
  const settled = outcomes as Record<string, { actual: boolean }>;
  const scored = log.filter((c) => settled[c.target]);
  const hits = (key: "ice" | "base") => scored.filter((c) => c[key] === settled[c.target]!.actual).length;
  return `<div class="rt-live"><div><strong>${name(current.target)} · Locked</strong><a href="#spread">Daily spread</a></div>
 <div><span>Without ice</span><b>${dir(current.base)}</b><span>With ice</span><b>${dir(current.ice)}</b></div>
 <small>Saved ${date(current.issued.slice(0, 10)).slice(0, -5)} · ${checks.failed ? "Check failed" : checks.review ? "GME report needs review" : "GME checked " + date(checks.checked.slice(0, 10))}</small>
 <small>${scored.length ? `Live hits · ${hits("base")}/${scored.length} baseline · ${hits("ice")}/${scored.length} route` : "Awaiting published monthly averages"}</small></div>`;
}
export function showDated(root: HTMLElement, mode = 0) {
  const result = [route, recent, expanded, original][mode]!;
  const rows: Row[] = result.rows;
  const nsr = mode < 2;
  const label = (r: Row) => (mode === 1 && !r.gap ? (r.ice === r.actual ? "Correct" : "Missed") : impact(r));
  const legend = mode === 1 ? ["Correct", "Missed", "Pending"] : ["Helped", "Hurt", "Same", "Gap"];
  const file = ["route", "route-2026", "extended", "dated"][mode];
  const method = nsr ? "route-ttf" : mode === 2 ? "ttf-gap-audit" : "dated-ttf";
  const findings = [
    "One extra correct call. No clear edge.",
    result.wins + result.losses === 0 ? "Both models made the same calls." : "Route ice vs. the baseline.",
    "Four fewer correct calls.",
    "Six fewer correct calls.",
  ];
  const place = nsr ? (mode === 0 ? "Northern Sea Route, mid-month ice" : "Northern Sea Route") : "Arctic-wide, monthly mean";
  root.innerHTML = `<div class="view-head">${answer({
    verdict: findings[mode]!,
    note: `${place}. With ice, ${result.ice} of ${result.n} calls were right. Without it, ${result.base}.`,
  })}</div>
 <section class="ac-block" aria-labelledby="dt-title"><div class="block-head"><h3 id="dt-title">Share of calls that were right</h3>
 <div class="switch dt-switch" role="group" aria-label="Replay">${["Route", "2026", "Arctic", "Original"].map((v, i) => `<button type="button" aria-pressed="${i === mode}">${v}</button>`).join("")}</div></div>
 ${accuracyTable("dt-title", [{ label: "Next month", n: result.n, base: result.base, ice: result.ice, p: mode === 1 ? null : result.p }])}</section>
 <div class="block-head dt-months"><h3>${mode === 1 ? "Every month of the 2026 replay" : "Every month, 2015–2025"}</h3></div>
 <div class="dt-layout">
 <div>
 <div class="dt-grid"><span></span>${"JFMAMJJASOND"
   .split("")
   .map((m) => `<span>${m}</span>`)
   .join("")}
 ${rows.map((r, i) => `${i % 12 === 0 ? `<b>${r.target.slice(0, 4)}</b>` : ""}<button type="button" class="dt-${label(r)}" aria-label="${name(r.target)} · ${label(r)}"></button>`).join("")}</div>
 <div class="dt-key">${legend.map((s) => `<span><i class="dt-${s}"></i>${s} ${rows.filter((r) => label(r) === s).length}</span>`).join("")}</div>
 ${mode === 1 ? live() : ""}</div>
 <div class="dt-receipt" aria-live="polite"></div>
 </div>
 ${mode !== 1 ? live() : ""}
 <details><summary>Method &amp; sources</summary>
 <p>Predict whether next month’s Dutch TTF spot average rises. Both models use the calendar and latest published price. One adds the annual change in ice. Only outcomes available by the cutoff enter training.</p>
 <p>${nsr ? "We count ice-covered sea cells within 35 km of a fixed Sabetta–Bering corridor. The U.S. National Ice Center’s 4 km IMS chart is a snapshot, not a ship track. We allow seven days after chart processing. Original publication times are unverified." : "This earlier comparison uses Arctic-wide sea ice extent."} ${mode === 1 ? "2026 is a separate replay. December requires the January GME report." : "June 2016 stays outside the matched sample. Paired year test p = " + result.p.toFixed(3) + "."}</p>
 <p>${mode === 3 ? "The original sample omits unavailable prices." : "August directions are inferred from October GME reports and used only after release."} Archives may contain corrections. Live scores require manual verification of new monthly prices. The daily spread is a separate test.</p>
 <a href="${repo}/docs/${method}.md">Rules</a> · <a href="${repo}/web/data/${file}-ttf.json">Replay</a> · <a href="${repo}/data/observatory/route-calls.json">Live log</a> · <a href="https://gme.mercatoelettrico.org/Home/Newsletter">GME</a></details>`;
  root.querySelectorAll<HTMLButtonElement>(".dt-switch button").forEach((button, i) => {
    button.onclick = () => {
      showDated(root, i);
      root
        .querySelector<HTMLButtonElement>('.dt-switch [aria-pressed="true"]')
        ?.focus({ preventScroll: true });
    };
  });
  const buttons = root.querySelectorAll<HTMLButtonElement>(".dt-grid button");
  function inspect(i: number) {
    const r = rows[i]!;
    const note =
      r.cover !== undefined
        ? `${name(r.iceMonth!)} · ${(r.cover * 100).toFixed(1)}% ice · ${(r.priorCover! * 100).toFixed(1)}% year before`
        : "";
    buttons.forEach((b, j) => {
      b.setAttribute("aria-pressed", String(i === j));
      b.tabIndex = i === j ? 0 : -1;
    });
    root.querySelector(".dt-receipt")!.innerHTML =
      `<div><strong>${name(r.target)}</strong><b>${label(r)}</b></div>
 ${
   r.base === undefined
     ? `<p>${r.gap}. ${r.target === "2016-06" ? "Missing Arctic comparison." : "No paired score."}</p>`
     : `
 <div>Without ice<b>${dir(r.base!)}</b></div><div>With ice<b>${dir(r.ice!)}</b></div><div>Actual<b>${r.actual === undefined ? "Pending" : dir(r.actual)}</b></div>
 <div class="dt-cut">Cutoff<b>${date(r.cutoff)}</b></div>
 <div><a href="${r.priceSource}">TTF published</a><b>${date(r.priceDate!)}</b></div>
 <div><a href="${r.iceSource}">${nsr ? "Ice eligible" : "Ice published"}</a><b>${date(r.iceDate!)}</b></div>
 ${r.known ? `<div><a href="${r.outcomeSource}">Outcome known</a><b>${date(r.known)}</b></div>` : ""}${note ? `<small>${note}</small><section class="rt-bars" aria-hidden="true"><i style="width:${100 * r.cover!}%"></i><i style="width:${100 * r.priorCover!}%"></i></section>` : ""}`
 }`;
  }
  buttons.forEach((b, i) => {
    b.onclick = b.onfocus = () => inspect(i);
    b.onkeydown = (e) => {
      const jump: Record<string, number> = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 12, ArrowUp: -12 };
      if (jump[e.key]) {
        e.preventDefault();
        buttons[i + jump[e.key]!]?.focus();
      }
    };
  });
  inspect(mode === 1 ? 11 : rows.findLastIndex((r) => r.ice !== r.base));
}
