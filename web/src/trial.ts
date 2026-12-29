import { overdue } from "./pulseReporting";
type Trade = {
  issued: string;
  size: number;
  sides: number[];
  symbol: string;
  target: string;
  entry?: number;
  open?: number[];
  net?: number[];
  exitDay?: string;
};
export type Trial = {
  lock: string;
  members: Record<string, Trade>;
  missed: string[];
  target: number;
  final?: { passed: boolean[]; lower: number[]; checked: string };
};
const labels = ["Original", "Fixed", "Adaptive", "Switch"];
const money = (n: number) =>
  n.toLocaleString("en-IE", {
    style: "currency",
    currency: "EUR",
    signDisplay: "exceptZero",
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  });
function value(trades: Trade[], key: "open" | "net", i: number, average = false) {
  if (!trades.length || trades.some((t) => !Number.isFinite(t[key]?.[i]))) return "TBA";
  const n = trades.reduce((a, t) => a + t[key]![i]!, 0);
  return `<b class="${n < 0 ? "neg" : "pos"}">${money(average ? n / trades.length : n)}</b>`;
}
type Feed = {
  trial252?: Trial;
  checked: string;
  lastSuccess?: string;
  failed: boolean;
  paperFailed?: boolean;
};
const steps = [30, 60, 90, 126, 252];
function complete(row: Trade) {
  return row.net?.length === labels.length && row.net.every(Number.isFinite);
}
export function checkpoints(rows: Trade[]) {
  return steps.map((n) => {
    const first = rows.slice(0, n);
    const count = first.filter(complete).length;
    return { n, count, sample: count === n ? first : [] };
  });
}
export function bindCheckpoints(box: HTMLElement, initial = "live") {
  const buttons = Array.from(box.querySelectorAll<HTMLButtonElement>("[data-step]"));
  function select(key: string) {
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.step === key));
    for (const panel of box.querySelectorAll<HTMLElement>("[data-score]"))
      panel.hidden = panel.dataset.score !== key;
  }
  for (const b of buttons) b.onclick = () => select(b.dataset.step!);
  select(buttons.some((b) => b.dataset.step === initial) ? initial : "live");
}
export function trialView(log: Feed | undefined, unavailable: boolean, fmt: (day: string) => string) {
  const trial = log?.trial252;
  if (!trial || !log) return log ? "Forward ledger unavailable" : "Checking forward ledger…";
  const entries = Object.entries(trial.members).sort(([a], [b]) => a.localeCompare(b));
  const rows = entries.map(([, r]) => r);
  const closed = rows.filter(complete);
  const open = rows.filter((r) => !r.net && r.entry != null);
  const pending = entries.find(([, r]) => !complete(r));
  const final = closed.length === 252 ? trial.final : undefined;
  const delayed = unavailable || log.failed || log.paperFailed || overdue(log, Date.now());
  const points = checkpoints(rows);
  const next = points.find((c) => c.count < c.n);
  const tabs = points
    .map(
      ({ n, count }) =>
        `<button type="button" data-step="${n}" aria-pressed="false" aria-controls="score-${n}" aria-label="${n === 252 ? "Final" : "Checkpoint"} · ${count} of ${n} closed">${n}<span><em style="width:${(100 * count) / n}%"></em></span></button>`,
    )
    .join("");
  const panels = points
    .map(({ n, count, sample }) => {
      const ready = sample.length === n;
      const verdict = n === 252 ? final : undefined;
      return `<div data-score="${n}" id="score-${n}" hidden>
    <div class="trialLine"><span>Model</span><span>Net P&amp;L</span><span>Per trade</span><span>${verdict ? "Result" : "Wins"}</span></div>
    ${labels.map((m, i) => `<div class="trialLine"><b>${m}</b><span>${value(sample, "net", i)}</span><span>${value(sample, "net", i, true)}</span><span>${verdict ? (verdict.passed[i] ? "Passed" : "Inconclusive") : ready ? sample.filter((t) => t.net![i]! > 0).length + " / " + n : "TBA"}</span></div>`).join("")}
    <small>${count} / ${n} closed · ${n === 252 ? "Final test" : "Interim results only"}${ready ? " · Through " + fmt(entries[n - 1]![0]) : ""}</small></div>`;
    })
    .join("");
  const head = final ? "Final result" : "Winning trades";
  return `<div class="heading"><h2>Live test · Rules frozen</h2><small>${delayed ? "Last recorded · " : ""}${fmt(log.checked)} · ${log.checked.slice(11, 16)} UTC</small></div>
 <div class="trialCounts"><strong>${closed.length} / 252 <small>closed</small></strong><span>${rows.length} issued · ${open.length} open · ${rows.length - closed.length - open.length} queued</span></div>
 <div class="stepHead"><span>Forecast checkpoints</span><span>${next ? "Next · " + next.n + " (" + (next.n - next.count) + " left)" : "All closed"}</span></div>
 <div class="stepTabs" role="group" aria-label="Forecast checkpoints"><button type="button" data-step="live" aria-pressed="true" aria-controls="score-live">Live</button>${tabs}</div>
 <div data-score="live" id="score-live">
 <div class="trialLine"><span>Model</span><span>Realized</span><span>Open P&amp;L</span><span>${head}</span></div>
 ${labels.map((m, i) => `<div class="trialLine"><b>${m}</b><span>${value(closed, "net", i)}</span><span>${value(open, "open", i)}</span><span>${final ? (final.passed[i] ? "Passed" : "Inconclusive") : closed.length ? closed.filter((t) => t.net![i]! > 0).length + " / " + closed.length : "TBA"}</span></div>`).join("")}
 <small>${pending ? "Oldest pending · " + fmt(pending[0]) + " · Est. exit " + fmt(pending[1].target) : final ? "Completed · " + fmt(final.checked) : "First eligible reference · 29 Dec 2026. The 28 Dec call is excluded."}</small>
 </div>
 ${panels}
 <details><summary>${final ? "Final profitability test" : "How we test for an edge"}</summary>
 <p>Checkpoints use the first 30, 60, 90 and 126 issued dates. Each waits for every trade in that group to close. Interim gains can reverse.</p>
 <p>One date counts once for all four models. Each uses the same size, no stops and €0.12/MWh in assumed costs. Paper entry at close one, exit at close seven. Open P&amp;L reserves both costs.</p>
 <p>After 252 closed trades per model, we test whether net profit stays above zero at the adjusted 95% lower bound. We resample 21-trade blocks to account for overlap. ${trial.missed.length} missed dates.</p>
 ${final ? labels.map((m, i) => `<div class="pCI"><span>${m} · Lower bound</span><span>${money(final.lower[i]!)}</span></div>`).join("") : ""}
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-forward252.md">Frozen rules</a> · <a href="/data/gaspulse.json">Live ledger</a></details>`;
}
