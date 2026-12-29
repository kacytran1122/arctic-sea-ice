import card from "../data/paper.json";
import "./paper.css";
const models = ["Original", "Fixed", "Adaptive", "Switch"];
type Order = {
  symbol: string;
  sides: number[];
  entryDay?: string;
  entry?: number;
  exitDay?: string;
  mark?: number;
  net?: number[];
  open?: number[];
};
export type Book = {
  orders: Record<string, Order>;
  asOf: string;
  reference: number;
  cost: number;
  missing: string[];
};
const eur = (v: number, digits = 0) =>
  v.toLocaleString("en-IE", {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    signDisplay: "exceptZero",
  });
const cell = (n: number, d = 0) => `<b class="${n >= 0 ? "pos" : "neg"}">${eur(n, d)}</b>`;
const row = (cells: string[], className = "") =>
  `<div class="pRow ${className}">${cells.map((c) => `<span>${c}</span>`).join("")}</div>`;
const range = card.curve.flat();
const lo = Math.min(0, ...range),
  hi = Math.max(0, ...range);
const y = (v: number) => (40 - (38 * (v - lo)) / (hi - lo)).toFixed(2);
function spark(i: number) {
  const points = [[0, 0, 0, 0], ...card.curve]
    .map((r, j) => `${((j * 250) / card.curve.length).toFixed(1)},${y(r[i]!)}`)
    .join(" ");
  return `<svg viewBox="0 0 250 42" preserveAspectRatio="none" role="img" aria-label="${models[i]} cumulative net at month end, 2020 through 2026"><path d="M0 ${y(0)}h250" stroke="#b3b8cc"/><polyline fill="none" stroke="#304ac5" stroke-width="1.7" vector-effect="non-scaling-stroke" points="${points}"/></svg>`;
}
export function researchPaper() {
  const stats = (label: string, values: number[]) => row([label, ...values.map((v) => cell(v))], "breakdown");
  return `<div class="heading"><h2>Net P&amp;L · 2020–26</h2><small>Simulation · ${card.n.toLocaleString("en-US")} trades each</small></div>
 ${row(["Model", "Cumulative", "Net", "Max drawdown"], "labels")}
 ${models.map((m, i) => row([m, spark(i), cell(card.net[i]!), cell(-card.drawdown[i]!)])).join("")}
 <small>1 MWh per trade · €0.12 round trip · Roll gaps possible. All 95% ranges include zero.</small>
 <details><summary>Costs, risk and annual P&amp;L</summary>
 ${row(["EUR", ...models], "breakdown labels")}
 ${stats("Gross", card.gross)}
 ${stats(
   "Costs",
   models.map(() => -card.n * card.cost),
 )}
 ${stats("Net", card.net)}
 ${stats("2× costs", card.stress)}
 ${stats("Days 1–10", card.early)}
 ${row(["Wins", ...card.wins.map((v) => ((100 * v) / card.n).toFixed(1) + "%")], "breakdown")}
 ${Object.entries(card.years)
   .map(([year, v]) => stats(year, v))
   .join("")}
 <p>Buy higher calls and short flat/down calls at the next close. Exit at close seven. Up to six positions overlap. Each side costs €0.01 in fees and €0.05 in slippage. Assumed costs total €${(card.n * card.cost).toFixed(2)} per model.</p>
 <p>Lines show month-end net. Drawdown uses daily marks. Years use exit dates. Days 1–10 covers ${card.earlyN} early-month signals to reduce roll exposure.</p>
 <p>95% range for average net per trade · 10,000 monthly resamples</p>
 ${models.map((m, i) => `<div class="pCI"><span>${m}</span><span>${eur(card.ci[0]![i]!, 2)} to ${eur(card.ci[1]![i]!, 2)}</span></div>`).join("")}
 <p>Every range includes zero. TTF=F lacks verified historical fills. No funding, margin or tax effects. One MWh is a reporting unit.</p></details>`;
}
export function livePaper(book: Book | undefined, failed: boolean, fmt: (s: string) => string) {
  if (!book) return "<h2>Paper trading</h2><small>Book unavailable</small>";
  const orders = Object.entries(book.orders).sort(([a], [b]) => b.localeCompare(a));
  const closed = orders.filter(([, o]) => o.net);
  const open = orders.filter(([, o]) => !o.net && o.entry != null);
  const queue = orders.length - closed.length - open.length;
  const latest = orders[0]?.[1];
  const side = (v: number) => (v === 1 ? "Long" : "Short");
  const total = (items: typeof orders, key: "open" | "net", i: number) =>
    items.length && items.every(([, o]) => o[key]?.[i] != null)
      ? cell(
          items.reduce((v, [, o]) => v + o[key]![i]!, 0),
          3,
        )
      : "TBA";
  const symbol = (o: Order) => (/^TTF[A-Z]\d\d\.NYM$/.test(o.symbol) ? o.symbol : "TBA");
  return `<div class="heading"><h2>Paper trading</h2><small>${queue} queued · ${open.length} open · ${closed.length} closed per model</small></div>
 ${failed || book.missing.length ? '<p class="neg">Price check incomplete · Totals may be partial</p>' : ""}
 ${row(["Model", "Latest side", "Open P&amp;L", "Realized"], "labels liveBook")}
 ${models.map((m, i) => row([m, latest ? side(latest.sides[i]!) : "TBA", total(open, "open", i), total(closed, "net", i)], "liveBook")).join("")}
 <small>${latest ? symbol(latest) + " · " : ""}1 MWh each · €${book.cost.toFixed(2)} round trip</small>
 <details><summary>Paper fills</summary>
 <p>TTF=F · €${book.reference.toFixed(3)}/MWh · ${fmt(book.asOf)}. Each trade uses one delivery month for both fills. Entry at the next close, exit at close seven. Open P&amp;L reserves both costs. Simulated orders only.</p>
 ${orders
   .slice(0, 10)
   .map(
     ([d, o]) =>
       `<p><b>${fmt(d)} · ${symbol(o)}</b><br>Entry · ${o.entry == null ? "TBA" : fmt(o.entryDay!) + " · €" + o.entry.toFixed(3)}<br>${o.net ? "Exit" : "Mark"} · ${o.mark == null ? "TBA" : fmt(o.exitDay ?? book.asOf) + " · €" + o.mark.toFixed(3)}<br>${models.map((m, i) => m + " " + side(o.sides[i]!).toLowerCase()).join(" · ")}</p>`,
   )
   .join("")}
 <a href="/data/gaspulse.json">Full ledger</a></details>`;
}
