import { decodeCells, type IceMap, type MapData } from "./data";

const ROUTE_ROW = 88; // just south of the route, counted from the top with north up
const DEPTH = 11; // rows of the map to draw
const FADE = 4; // rows of real ice shown before the page takes over
const SMALLEST_SQUARE = 6; // pixels
const LAND = 5;

/** Class of the ice in each square going north from the route, one list per map column. */
function columnsGoingNorth(maps: MapData, ice: IceMap): number[][] {
  const cells = decodeCells(ice.cells, maps.rows * maps.columns).reverse(); // north up, as on the map
  return Array.from({ length: maps.columns }, (_, column) =>
    Array.from({ length: ROUTE_ROW }, (_, step) => cells[(ROUTE_ROW - step) * maps.columns + column]!),
  );
}

/** How far north open water reaches in each column. Land counts as open, so it leaves no mark. */
export function reach(column: number[]): number {
  const first = column.findIndex((c) => c > 0 && c !== LAND);
  return first < 0 ? column.length : first;
}

/** The lower edge of the blue header: the real ice edge, north side down. */
export function iceEdge(maps: MapData, ice: IceMap, width: number): SVGSVGElement {
  const columns = columnsGoingNorth(maps, ice);
  const size = Math.max(SMALLEST_SQUARE, width / columns.length);
  const shown = Math.ceil(width / size);
  const start = Math.floor((columns.length - shown) / 2);
  const visible = columns.slice(start, start + shown);
  const nearest = Math.min(...visible.map(reach));

  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("width", String(width));
  svg.setAttribute("height", String(DEPTH * size));
  svg.setAttribute("shape-rendering", "crispEdges");
  visible.forEach((column, i) => {
    const from = reach(column);
    const top = Math.min(from - nearest, DEPTH - 1);
    const square = (row: number, height: number, fill: string): void => {
      const rect = document.createElementNS(svg.namespaceURI, "rect");
      const place = { x: i * size, y: row * size, width: size + 0.5, height: height * size };
      for (const [name, value] of Object.entries(place)) rect.setAttribute(name, String(value));
      rect.setAttribute("style", `fill: ${fill}`);
      svg.append(rect);
    };
    square(top, DEPTH - top, "var(--surface)");
    if (from - nearest >= DEPTH) return; // the ice is too far north to show
    for (let row = 0; row < FADE && top + row < DEPTH - 1; row += 1) {
      const kind = column[from + row];
      if (kind !== undefined && kind > 0 && kind < 4) square(top + row, 1, `var(--ice-${kind})`);
    }
  });
  return svg as SVGSVGElement;
}
