import * as Plot from "@observablehq/plot";
import { decodeCells, type IceMap, type MapData } from "../data";

/** Open water, then thicker and thicker ice, then land. */
const CLASS_COLOURS = [0, 1, 2, 3, 4, 5].map((n) => `var(--ice-${n})`);

/** Label positions in grid cells, already turned so that north is up. */
const SEAS = [
  { name: "Kara Sea", x: 55, y: 62 },
  { name: "Laptev Sea", x: 107, y: 76 },
  { name: "East Siberian Sea", x: 141, y: 93 },
  { name: "Chukchi Sea", x: 172, y: 76 },
];
const PLACES = [
  { name: "Vilkitsky Strait", x: 78, y: 77, dx: 0, dy: 8, anchor: "end" as const },
  { name: "Bering Strait", x: 194, y: 87, dx: 0, dy: 26, anchor: "end" as const },
];

/** The satellite grid has Russia at the top. Turning it half way round puts north up. */
const turn = (map: MapData, [row, column]: [number, number]): [number, number] => [
  map.columns - 1 - column + 0.5,
  map.rows - 1 - row + 0.5,
];

export function iceMap(maps: MapData, ice: IceMap, width: number): SVGSVGElement | HTMLElement {
  const { rows, columns } = maps;
  const cells = decodeCells(ice.cells, rows * columns).reverse();
  const course = (ice.path ?? []).map((step) => turn(maps, step));
  const small = width < 520;
  return Plot.plot({
    width,
    height: Math.round((width * rows) / columns),
    margin: 0,
    x: { domain: [0, columns], axis: null },
    y: { domain: [rows, 0], axis: null },
    color: { type: "ordinal", domain: [0, 1, 2, 3, 4, 5], range: CLASS_COLOURS.map(resolve) },
    marks: [
      Plot.raster(cells, {
        width: columns,
        height: rows,
        x1: 0,
        x2: columns,
        y1: 0,
        y2: rows,
        imageRendering: "pixelated",
      }),
      Plot.line(course, { curve: "basis", stroke: "var(--course-halo)", strokeWidth: 5.5 }),
      Plot.line(course, { curve: "basis", stroke: "var(--course)", strokeWidth: 3 }),
      Plot.text(SEAS, {
        x: "x",
        y: "y",
        text: "name",
        fontSize: small ? 10 : 13,
        fill: "var(--map-ink)",
        stroke: "var(--map-halo)",
        strokeWidth: 4,
      }),
      ...PLACES.map((place) =>
        Plot.text([place], {
          x: "x",
          y: "y",
          text: "name",
          dx: place.dx,
          dy: place.dy,
          textAnchor: place.anchor,
          fontSize: small ? 9 : 11,
          fill: "var(--map-ink)",
          stroke: "var(--map-halo)",
          strokeWidth: 3,
        }),
      ),
    ],
  });
}

/** Canvas pixels cannot use CSS variables, so look the colour up first. */
function resolve(variable: string): string {
  const name = variable.slice(4, -1);
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
