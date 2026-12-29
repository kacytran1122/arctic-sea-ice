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
function value(trades: Trade[], key: "open" | "net", i: number) {
  if (!trades.length || trades.some((t) => !Number.isFinite(t[key]?.[i]))) return "TBA";
  const n = trades.reduce((a, t) => a + t[key]![i]!, 0);
  return `<b class="${n < 0 ? "neg" : "pos"}">${money(n)}</b>`;
}
type Feed = {
  trial252?: Trial;
  checked: string;
  lastSuccess?: string;
  failed: boolean;
  paperFailed?: boolean;
};
export function trialView(log: Feed | undefined, unavailable: boolean, fmt: (day: string) => string) {
  const trial = log?.trial252;
  if (!trial || !log) return log ? "Forward ledger unavailable" : "Checking forward ledger…";
  const entries = Object.entries(trial.members).sort(([a], [b]) => a.localeCompare(b));
  const rows = entries.map(([, r]) => r);
  const closed = rows.filter((r) => r.net);
  const open = rows.filter((r) => !r.net && r.entry != null);
  const pending = entries.find(([, r]) => !r.net);
  const final = closed.length === 252 ? trial.final : undefined;
  const delayed = unavailable || log.failed || log.paperFailed || overdue(log, Date.now());
  const grid = Array.from(
    { length: 252 },
    (_, i) => `<i class="${rows[i]?.net ? "done" : rows[i] ? "pending" : ""}"></i>`,
  ).join("");
  const head = final ? "Final result" : "Winning trades";
  return `<div class="heading"><h2>Live test · Rules frozen</h2><small>${delayed ? "Last recorded · " : ""}${fmt(log.checked)} · ${log.checked.slice(11, 16)} UTC</small></div>
 <div class="trialCounts"><strong>${closed.length} / 252 <small>closed</small></strong><span>${rows.length} issued · ${open.length} open · ${rows.length - closed.length - open.length} queued</span></div>
 <div class="trialGrid" aria-hidden="true">${grid}</div>
 <div class="trialLine"><span>Model</span><span>Realized</span><span>Open P&amp;L</span><span>${head}</span></div>
 ${labels.map((m, i) => `<div class="trialLine"><b>${m}</b><span>${value(closed, "net", i)}</span><span>${value(open, "open", i)}</span><span>${final ? (final.passed[i] ? "Passed" : "Inconclusive") : closed.length ? closed.filter((t) => t.net![i]! > 0).length + " / " + closed.length : "TBA"}</span></div>`).join("")}
 <small>${pending ? "Oldest pending · " + fmt(pending[0]) + " · Est. exit " + fmt(pending[1].target) : final ? "Completed · " + fmt(final.checked) : "First eligible reference · 29 Dec 2026. The 28 Dec call is excluded."}</small>
 <details><summary>${final ? "Final profitability test" : "How we test for an edge"}</summary>
 <p>One date counts once for all four models. Each uses the same size, no stops and €0.12/MWh in assumed costs. Paper entry at close one, exit at close seven. Open P&amp;L reserves both costs.</p>
 <p>After 252 closed trades per model, we test whether net profit stays above zero at the adjusted 95% lower bound. We resample 21-trade blocks to account for overlap. ${trial.missed.length} missed dates.</p>
 ${final ? labels.map((m, i) => `<div class="pCI"><span>${m} · Lower bound</span><span>${money(final.lower[i]!)}</span></div>`).join("") : ""}
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-forward252.md">Frozen rules</a> · <a href="/data/gaspulse.json">Live ledger</a></details>`;
}
