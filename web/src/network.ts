type Row = {
  month: string;
  price: number;
  delta: number;
  up: boolean;
  calls: boolean[];
  p: number;
  usual: number;
};
export type Network = {
  rows: Row[];
  pipes: number;
  nodes: number;
  terminals: number;
  sites: number;
  backup: number[];
  correct: number[];
  ci: number[];
  n: number;
  brier: number[];
  wins: number;
  losses: number;
  train: number;
};
type Geometry = { lines: number[][]; flow: [number, number][][]; lng: [number, number][] };
const signed = (n: number) => (n > 0 ? "+" : "") + n.toFixed(1);
export function history(n: Network) {
  const labels = ["Calendar", "+ Ice", "+ Gas network"];
  const gap = (100 * (n.correct[2]! - n.correct[0]!)) / n.n;
  return `<div class="labgrid replay-eu">
<div><div class="caption">European gas · Aug–Oct 2004–2026</div>
${labels
  .map((label, i) => {
    const v = n.correct[i]!,
      pct = ((100 * v) / n.n).toFixed(1);
    return `<div class="result-line"><span>${label}</span><div><i style="width:${pct}%"></i></div><strong>${pct}%</strong><small>${v}/${n.n}</small></div>`;
  })
  .join("")}
<small>${signed(gap)} percentage points · 95% interval ${n.ci.map((x) => signed(100 * x)).join(" to ")}</small></div>
<div><div class="caption">Could be luck · ${n.rows.filter((x) => x.calls[1] !== x.calls[2]).length} calls changed by network</div>
<div class="month-matrix">${["Aug", "Sep", "Oct"]
    .map(
      (name, i) =>
        `<div><small>${name}</small>${n.rows
          .filter((_, j) => j % 3 === i)
          .map((r) => {
            const k = r.calls[0] === r.calls[2] ? "same" : r.calls[2] === r.up ? "win" : "miss";
            return `<button type="button" data-month="${r.month}" class="${k}" aria-label="${r.month} · ${k}">${k === "same" ? "" : k === "win" ? "+" : "−"}</button>`;
          })
          .join("")}</div>`,
    )
    .join("")}</div>
<div class="labrow"><small>2004</small><small><strong>+ ${n.wins} corrected</strong> · <span class="loss">− ${n.losses} lost</span> · grey unchanged</small><small>2026</small></div>
<small id="call-info" aria-live="polite">Select a month to see the actual price.</small></div></div>
<details><summary>Model &amp; evidence</summary><p><a href="https://huggingface.co/amazon/chronos-2">Chronos-2</a>, a pretrained general time-series model, forecasts four seas from satellite ice. A classifier trained on ${n.train} earlier months estimates day-seven opening. Ice probability error (Brier, lower is better) fell from ${n.brier[0]!.toFixed(3)} to ${n.brier[1]!.toFixed(3)}.</p>
<p>We compare monthly <a href="https://fred.stlouisfed.org/series/PNGASEUUSDM">IMF European gas</a> direction with five-year seasonality, adding ice, then replacing the ice adjustment with simulated backup demand. The 95% interval resamples whole years. Modern weights and a fixed network were applied retrospectively. Diversions are assumed. No evidence of causation or trading profit.</p>
<a href="https://github.com/kacytran1122/arctic-sea-ice/blob/main/docs/network-test.md">Locked rules</a></details>`;
}
export function inspect(root: HTMLElement, n: Network) {
  root.querySelectorAll<HTMLButtonElement>("[data-month]").forEach((b) => {
    const r = n.rows.find((x) => x.month === b.dataset.month)!;
    function select() {
      root.querySelector(".month-matrix [aria-pressed=true]")?.removeAttribute("aria-pressed");
      b.setAttribute("aria-pressed", "true");
      const arrow = (v: boolean) => (v ? "up" : "down");
      root.querySelector("#call-info")!.textContent =
        `${r.month} · $${r.price.toFixed(2)}/MMBtu ${arrow(r.up)} · Calendar ${arrow(r.calls[0]!)} · Ice ${arrow(r.calls[1]!)} · Network ${arrow(r.calls[2]!)}`;
    }
    b.onclick = select;
    b.onfocus = select;
  });
}
export async function pipeline(canvas: HTMLCanvasElement, readCount: () => number) {
  const response = await fetch("/pipes.json");
  if (!response.ok) throw Error("Pipeline geometry unavailable");
  const g: Geometry = await response.json();
  const ctx = canvas.getContext("2d")!;
  const point = (lon: number, lat: number): [number, number] => [
    425 + (lon - 14) * 14 * Math.cos((lat * Math.PI) / 180),
    572 - (lat - 30) * 14,
  ];
  const paths = g.lines.map((line) => {
    const path = new Path2D();
    for (let i = 0; i < line.length; i += 2) {
      const [x, y] = point(line[i]! / 100, line[i + 1]! / 100);
      if (i === 0) path.moveTo(x, y);
      else path.lineTo(x, y);
    }
    return path;
  });
  function paint() {
    ctx.setTransform(2, 0, 0, 2, 0, 0);
    ctx.clearRect(0, 0, 850, 584);
    ctx.strokeStyle = "#b7c9c4";
    ctx.lineWidth = 1.6;
    for (const path of paths) ctx.stroke(path);
    ctx.strokeStyle = "#00664d";
    for (const [i, mw] of g.flow[readCount()]!) {
      ctx.lineWidth = 1.7 + Math.min(4, Math.sqrt(mw) / 6);
      ctx.stroke(paths[i]!);
    }
    for (const [x, y] of g.lng) {
      ctx.fillStyle = "#b55517";
      ctx.beginPath();
      ctx.arc(...point(x, y), 4, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.font = "bold 19px system-ui";
    ctx.textAlign = "center";
    ctx.lineWidth = 4;
    ctx.strokeStyle = "#f3f8f5";
    ctx.fillStyle = "#254339";
    for (const [name, x, y] of [
      ["UK", -3, 54],
      ["DE", 10, 51],
      ["FR", 2, 47],
      ["IT", 12, 43],
      ["ES", -4, 40],
      ["PL", 19, 52],
      ["TR", 34, 39],
      ["NO", 10, 62],
    ] as const) {
      ctx.strokeText(name, ...point(x, y));
      ctx.fillText(name, ...point(x, y));
    }
  }
  paint();
  return paint;
}
