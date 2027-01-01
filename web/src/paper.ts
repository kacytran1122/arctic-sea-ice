import earlier from "../data/pre2020.json";
import equal from "../data/equal.json";
import risk from "../data/risk.json";
import card from "../data/paper.json";
import "./paper.css";
const models = ["Original", "Fixed", "Adaptive", "Switch"];
type Position = { trigger?: string; exit?: string; net?: number; open?: number; price?: number };
type Overlay = { size: number; distance: number; seen: string[]; positions: Position[]; entry?: number };
type Order = {
  sizing?: { size: number; open?: number[]; net?: number[] };
  risk?: Overlay;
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
function spark(i: number, curve = card.curve) {
  const range = curve.flat();
  const lo = Math.min(0, ...range),
    hi = Math.max(0, ...range);
  const y = (v: number) => (40 - (38 * (v - lo)) / (hi - lo)).toFixed(2);

  const points = [[0, 0, 0, 0], ...curve]
    .map((r, j) => `${((j * 250) / curve.length).toFixed(1)},${y(r[i]!)}`)
    .join(" ");
  return `<svg viewBox="0 0 250 42" preserveAspectRatio="none" role="img" aria-label="${models[i]} cumulative net at month end, 2020 through 2026"><path d="M0 ${y(0)}h250" stroke="#b3b8cc"/><polyline fill="none" stroke="#304ac5" stroke-width="1.7" vector-effect="non-scaling-stroke" points="${points}"/></svg>`;
}
function comparison(i: number, k: "net" | "drawdown") {
  const values = [risk.base[k][i]!, risk.both[k][i]!];
  const max = Math.max(...risk.base[k], ...risk.both[k]);
  return `<div class="pairBars">${values.map((v, j) => `<div><i style="width:${(100 * v) / max}%"></i><b aria-label="${j ? "With controls" : "Baseline"} ${k}">${eur(k === "net" ? v : -v)}</b></div>`).join("")}</div>`;
}
function riskPanel() {
  const details = [
    ["Baseline", risk.base],
    ["Stops", risk.stops],
    ["Sizing", risk.sizing],
    ["Both", risk.both],
  ] as const;
  return `<div class="heading"><h2>Trading risk · 2020–26</h2><small>${card.n.toLocaleString("en-US")} simulated trades each</small></div>
 <div class="riskKey"><span>1 MWh</span><span>Stops + sizing</span></div>
 <div class="riskGrid labels"><span>Model</span><span>Net profit</span><span>Max drawdown</span></div>
 ${models.map((m, i) => `<div class="riskGrid"><b>${m}</b>${comparison(i, "net")}${comparison(i, "drawdown")}</div>`).join("")}
 <small>Lower drawdown and profit in all four models. Average entry · ${risk.mean.toFixed(3)} MWh. Roll gaps possible.</small>
 <details><summary>Cost and risk breakdown</summary>
 ${(["net", "drawdown"] as const)
   .map(
     (k) => `<p><b>${k === "net" ? "Net profit" : "Max drawdown"}</b></p>
 ${row(["EUR", ...models], "breakdown labels")}
 ${details.map(([name, data]) => row([name, ...data[k].map((v) => cell(k === "net" ? v : -v))], "breakdown")).join("")}
 ${row(["Scaled¹", ...risk.base[k].map((v) => cell((k === "net" ? v : -v) * risk.mean))], "breakdown")}`,
   )
   .join("")}
 ${row(["Early exits", ...risk.both.early.map(String)], "breakdown")}
 <p>¹ Baseline at the average trade size, calculated after the test.</p>
 <p>Stop distance equals twice the volatility of the last 20 daily price changes, minimum €0.50/MWh. Size equals €1 divided by that distance, capped at 1 MWh. A breach at close exits at the next close. Losses can exceed €1.</p>
 <p>95% range for the change in total profit · 10,000 monthly resamples</p>
 ${models.map((m, i) => `<div class="pCI"><span>${m}</span><span>${eur(risk.ci[0]![i]!)} to ${eur(risk.ci[1]![i]!)}</span></div>`).join("")}
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-risk.md">Test rules</a></details>
 <details><summary>Why three drawdowns match</summary>
 <p>Original, Adaptive and Switch held identical daily net positions from 5 Oct 2021 to 31 Mar 2022. All three lost €1,978 from peak to trough. Fixed differed on 33 days.</p>
 <p>With controls, the same three models lost €126 from 5 Oct 2021 to 23 May 2022.</p></details>`;
}
function liveRisk(orders: [string, Order][], failed: boolean, fmt: (d: string) => string) {
  const trades = orders.filter(([, o]) => o.risk);
  const current = trades[0]?.[1];
  if (!current?.risk) return "<small>Risk controls · TBA</small>";
  const r = current.risk;
  const positions = (i: number) => trades.map(([, o]) => o.risk!.positions[i]!);
  const value = (i: number, key: "open" | "net") => {
    const amounts = positions(i)
      .map((p) => p[key])
      .filter((n): n is number => n != null);
    return !amounts.length || failed
      ? "TBA"
      : cell(
          amounts.reduce((a, b) => a + b, 0),
          3,
        );
  };
  const status = (p: Position) =>
    p.exit
      ? p.trigger
        ? "Stopped"
        : "Closed"
      : p.trigger
        ? "Exit next"
        : p.open != null
          ? "Open"
          : "Queued";
  return `<div class="heading"><h2>Stops + sizing</h2><small>Latest · ${fmt(trades[0]![0])}</small></div>
 ${row(["Model", "Latest", "Open P&amp;L", "Realized"], "labels liveBook")}
 ${models.map((m, i) => row([m, status(r.positions[i]!), value(i, "open"), value(i, "net")], "liveBook")).join("")}
 <small>${r.size.toFixed(3)} MWh · Stop distance €${r.distance.toFixed(2)}/MWh · Next-close exit</small>
 <details><summary>Risk positions</summary>
 <p>Latest entry · ${r.entry == null ? "TBA" : "€" + r.entry.toFixed(3)}. A close beyond the stop queues an exit for the following close. Gaps can increase losses.</p>
 ${row(["Model", "Stop €/MWh", "Open", "Early exits"], "labels liveBook")}
 ${models
   .map((m, i) =>
     row(
       [
         m,
         r.entry == null ? "TBA" : (r.entry - current.sides[i]! * r.distance).toFixed(3),
         String(positions(i).filter((p) => p.open != null).length),
         String(
           trades.filter(([, o]) => {
             const p = o.risk!.positions[i]!;
             return p.exit && p.trigger && p.exit !== o.exitDay;
           }).length,
         ),
       ],
       "liveBook",
     ),
   )
   .join("")}
 ${trades
   .slice(0, 10)
   .map(
     ([d, o]) =>
       `<p>${fmt(d)} · ${o.risk!.size.toFixed(3)} MWh · ${o.risk!.positions.map((p, i) => models[i] + " " + status(p) + (p.exit ? " " + fmt(p.exit) : "")).join(" · ")}</p>`,
   )
   .join("")}</details>`;
}
function earlierTest() {
  const { ice, nymex } = earlier;
  const limit = Math.max(...ice.net.concat(nymex.net).map(Math.abs));
  const bar = (v: number) =>
    `<span class="lossBar"><i style="width:${(Math.abs(v) * 100) / limit}%"></i><b>${eur(v, 2)}</b></span>`;
  const comparison = (
    name: string,
    data: typeof ice,
  ) => `<p><b>${name} · ${data.n} trades per model</b><br>${data.first} to ${data.last} · ${data.mean.toFixed(3)} MWh average</p>
 ${row(["Model", "Drawdown", "Fixed lead", "95% range"], "labels earlyRow")}
 ${[1, 0, 2, 3].map((i) => row([models[i]!, eur(-data.drawdown[i]!, 2), i === 1 ? "Fixed" : data.different[i] === 0 ? "Identical" : eur(data.gap[i]!, 2), i === 1 ? "Reference" : data.different[i] === 0 ? "Same trades" : eur(data.ci[0]![i]!) + " to " + eur(data.ci[1]![i]!)], "earlyRow")).join("")}`;
  return `<div class="heading"><h2>2019 · All four lost money</h2><small>Simulated net P&amp;L</small></div>
 <div class="earlyGrid labels"><span>Model</span><span>ICE · ${ice.n} trades</span><span>NYMEX · ${nymex.n} trades</span></div>
 ${models.map((m, i) => `<div class="earlyGrid ${i === 1 ? "fixedLead" : ""}"><b>${m}</b>${bar(ice.net[i]!)}${bar(nymex.net[i]!)}</div>`).join("")}
 <small>Same sizing rule · No stops · €0.12/MWh round trip</small>
 <p>Fixed tied Switch on ICE and trailed Original on NYMEX. The earlier backtest used 2019 NYMEX prices for training.</p>
 <details><summary>Why the results repeat</summary>
 <p>On ICE, Fixed and Switch made the same calls. Adaptive matched Original. Four models produced two sets of trades.</p>
 <p>ICE is a separate feed for the same market. NYMEX was used in training. Each replay starts with empty decision histories and learns only from settled outcomes. Each needs 274 closes before it can trade.</p>
 ${comparison("ICE", ice)}${comparison("NYMEX", nymex)}
 <p>Fixed lead measures Fixed minus each peer. Every adjusted range includes zero. The two feeds have different trading calendars and can roll contracts on different dates. Neither is an independent test.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-pre2020.md">Sources and test rules</a></details>`;
}
function sameSize() {
  const rank = [1, 2, 3, 0];
  const rivals = rank.slice(1);
  const w = equal.windows;
  return `<div class="heading"><h2>Same risk budget · 2020–26</h2><small>${equal.n.toLocaleString("en-US")} simulated trades each</small></div>
 ${row(["Model", "Cumulative", "Net P&amp;L", "Max drawdown"], "labels")}
 ${rank.map((i) => row([models[i]!, spark(i, equal.curve), cell(equal.net[i]!), cell(-equal.drawdown[i]!)], i === 1 ? "fixedLead" : "")).join("")}
 <small>Dynamic sizing · No stops · €${card.cost} per MWh round trip</small>
 <p>Fixed led in ${equal.leads} of 7 years. The €${equal.gap[2]!.toFixed(2)} lead over Adaptive could be luck.</p>
 <details><summary>Fixed vs peers · ${w.n.toLocaleString("en-US")} windows</summary>
 ${row(["Peer", "Fixed wins", "Ties", "Losses"], "labels liveBook")}
 ${rivals.map((i) => row([models[i]!, String(w.wins[i]), String(w.ties[i]), String(w.n - w.wins[i]! - w.ties[i]!)], "liveBook")).join("")}
 <p>Each window covers 252 trades. Windows overlap. The chart below shows annual net P&amp;L including open positions at year-end.</p>
 ${row(["Year", ...models], "breakdown labels")}
 ${equal.years.map((values, j) => row([String(2020 + j), ...values.map((v) => cell(v))], "breakdown")).join("")}
 <p>Fixed’s net advantage · Adjusted 95% ranges</p>
 ${rivals.map((i) => `<div class="pCI"><span>${models[i]} · ${eur(equal.gap[i]!)}</span><span>${eur(equal.ci[0]![i]!)} to ${eur(equal.ci[1]![i]!)}</span></div>`).join("")}
 <p>20,000 paired resamples of 28 quarters, adjusted for three comparisons. All ranges include zero. We chose Fixed after seeing these dates.</p>
 <p>Each trade targets up to €1 for a move of two daily standard deviations. All models use the same size, averaging ${equal.mean.toFixed(3)} MWh. Up to six trades overlap. Losses can exceed €1. Net exposure varies with direction.</p>
 <p>Enter at close one and exit at close seven. Lines show month-end net. Drawdown uses daily prices. Continuous TTF prices can include roll gaps.</p>
 <a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/gaspulse-equal.md">Test rules</a></details>`;
}
export function researchPaper() {
  const stats = (label: string, values: number[]) => row([label, ...values.map((v) => cell(v))], "breakdown");
  return `${earlierTest()}<details><summary>2020–26 · Same risk budget</summary>${sameSize()}</details><details><summary>Stops vs sizing</summary>${riskPanel()}</details><details><summary>1 MWh baseline · P&amp;L history</summary>
 ${row(["Model", "Cumulative", "Net", "Max drawdown"], "labels")}
 ${models.map((m, i) => row([m, spark(i), cell(card.net[i]!), cell(-card.drawdown[i]!)])).join("")}
 <small>1 MWh per trade · €0.12 round trip · Roll gaps possible. All 95% ranges include zero.</small>
 <p>Baseline costs and annual P&amp;L</p>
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
  const sized = orders.filter(([, o]) => o.sizing);
  const latestSized = sized[0]?.[1];
  const scaled = (i: number, key: "net" | "open") => {
    const items = sized.filter(([, o]) => (key === "net" ? o.net : !o.net && o.entry != null));
    if (
      !items.length ||
      items.some(([, o]) => o.sizing?.[key]?.[i] == null) ||
      (key === "open" && (failed || book.missing.length))
    )
      return "TBA";
    return cell(
      items.reduce((v, [, o]) => v + o.sizing![key]![i]!, 0),
      3,
    );
  };
  return `<div class="heading"><h2>Paper trading · No stops</h2><small>${queue} queued · ${open.length} open · ${closed.length} closed per model</small></div>
 ${failed || book.missing.length ? '<p class="neg">Price check incomplete · Totals may be partial</p>' : ""}
 ${
   latestSized?.sizing
     ? `
 ${row(["Model", "Latest side", "Open P&amp;L", "Realized"], "labels liveBook")}
 ${[1, 2, 3, 0].map((i) => row([models[i]!, side(latestSized.sides[i]!), scaled(i, "open"), scaled(i, "net")], i === 1 ? "liveBook fixedLead" : "liveBook")).join("")}
 <small>${symbol(latestSized)} · ${latestSized.sizing.size.toFixed(3)} MWh each · Exit at close seven</small>
 `
     : "<small>Dynamic sizing · TBA</small>"
 }
 <details><summary>Stops + sizing</summary>${liveRisk(orders, failed || !!book.missing.length, fmt)}</details>
 <details><summary>1 MWh baseline and fills</summary>
 <p><b>1 MWh baseline</b></p>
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
 <a href="/data/gaspulse.json">Full ledger</a></details></details>`;
}
