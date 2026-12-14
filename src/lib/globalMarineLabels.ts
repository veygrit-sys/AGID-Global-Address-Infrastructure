import catalogue from '../data/globalMarineLabels.json';
import { marineRingPacks } from '../data/global-marine-labels/index';

export interface GlobalMarineLabel {
  id: string;
  name: string;
  source: string;
}

interface PolygonPart {
  bounds: number[]; // west, south, east, north; parts are split at the antimeridian
  rings: number[][][]; // exterior followed by holes, in [longitude, latitude] order
}

interface MarineArea extends GlobalMarineLabel {
  parts: PolygonPart[];
}

type Edge = { a: number[]; b: number[]; hole: boolean };
type IndexedPart = { label: GlobalMarineLabel; part: PolygonPart; bands?: Edge[][] };

// Shoelace area in the source coordinate plane, used only to order overlapping labels.
function ringArea(ring: number[][]) {
  let twiceArea = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    twiceArea += ring[j][0] * ring[i][1] - ring[i][0] * ring[j][1];
  }
  return Math.abs(twiceArea) / 2;
}

function footprint(area: MarineArea) {
  return area.parts.reduce((sum, { rings }) =>
    sum + ringArea(rings[0]) - rings.slice(1).reduce((holes, ring) => holes + ringArea(ring), 0), 0);
}

// -1 means on the edge, 1 means the open eastward ray crosses it, 0 means neither.
function edgeHit(a: number[], b: number[], lon: number, lat: number) {
  const x = a[0], y = a[1], px = b[0], py = b[1];
  if (lat < Math.min(y, py) || lat > Math.max(y, py)) return 0;
  if (lon >= Math.min(x, px) && lon <= Math.max(x, px)
      && (lon - x) * (py - y) === (lat - y) * (px - x)) return -1;
  return (y > lat) !== (py > lat) && lon < x + (px - x) * (lat - y) / (py - y) ? 1 : 0;
}

function inRing(ring: number[][], lon: number, lat: number) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const hit = edgeHit(ring[i], ring[j], lon, lat);
    if (hit < 0) return true;
    if (hit > 0) inside = !inside;
  }
  return inside;
}

// Only edges spanning the query latitude can meet the horizontal ray. Complex shorelines are
// indexed once on first use; rings and polygon coordinates remain shared with the catalogue.
const LATITUDE_BANDS = 128;
function latitudeBand(lat: number, south: number, north: number) {
  return Math.max(0, Math.min(LATITUDE_BANDS - 1, Math.floor(LATITUDE_BANDS * (lat - south) / (north - south))));
}
function indexEdges(part: PolygonPart) {
  const bands: Edge[][] = Array.from({ length: LATITUDE_BANDS }, () => []);
  const [, south, , north] = part.bounds;
  for (let r = 0; r < part.rings.length; r++) {
    const ring = part.rings[r];
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const a = ring[i], b = ring[j];
      const first = latitudeBand(Math.min(a[1], b[1]), south, north);
      const last = latitudeBand(Math.max(a[1], b[1]), south, north);
      const edge = { a, b, hole: r > 0 };
      for (let y = first; y <= last; y++) bands[y].push(edge);
    }
  }
  return bands;
}
function inPart(entry: IndexedPart, lon: number, lat: number, holesOnly: boolean) {
  const { part } = entry;
  if (part.rings.length <= 64 && part.rings[0].length <= 512) {
    if (!holesOnly && !inRing(part.rings[0], lon, lat)) return false;
    for (let i = 1; i < part.rings.length; i++) {
      if (inRing(part.rings[i], lon, lat)) return holesOnly;
    }
    return !holesOnly;
  }
  entry.bands ??= indexEdges(part);
  let inside = false, onExterior = false;
  const [, south, , north] = part.bounds;
  for (const { a, b, hole } of entry.bands[latitudeBand(lat, south, north)]) {
    if (holesOnly && !hole) continue;
    const hit = edgeHit(a, b, lon, lat);
    if (hit < 0) {
      if (hole) return holesOnly;
      onExterior = true;
    } else if (hit > 0) inside = !inside;
  }
  return inside || onExterior;
}

const column = (lon: number) => Math.min(35, Math.floor((lon + 180) / 10));
const row = (lat: number) => Math.min(17, Math.floor((lat + 90) / 10));

/** Build a lookup for cartographic names. The caller decides whether the location is marine water. */
export function createMarineLabelLookup(areas: MarineArea[]) {
  const buckets = new Map<number, IndexedPart[]>();
  const ordered = areas.map(area => ({ area, size: footprint(area) })).sort((a, b) =>
    a.size - b.size || (a.area.id < b.area.id ? -1 : a.area.id > b.area.id ? 1 : 0));

  for (const { area } of ordered) {
    const label = { id: area.id, name: area.name, source: area.source };
    for (const part of area.parts) {
      const [west, south, east, north] = part.bounds;
      const entry = { label, part };
      const columns = new Set<number>();
      for (let x = column(west); x <= column(east); x++) columns.add(x);
      if (east === 180) columns.add(0);
      for (let y = row(south); y <= row(north); y++) {
        for (const x of columns) {
          const key = y * 36 + x;
          const bucket = buckets.get(key);
          if (bucket) bucket.push(entry);
          else buckets.set(key, [entry]);
        }
      }
    }
  }
  return function* (lat: number, longitude: number, holesOnly = false): Generator<GlobalMarineLabel, undefined> {
    if (!Number.isFinite(lat) || Math.abs(lat) > 90 || !Number.isFinite(longitude)) return;
    let lon = longitude % 360;
    if (lon >= 180) lon -= 360;
    if (lon < -180) lon += 360;
    const candidates = buckets.get(row(lat) * 36 + column(lon));
    if (!candidates) return;
    for (const entry of candidates) {
      const [west, south, east, north] = entry.part.bounds;
      const x = lon === -180 && east === 180 && west > -180 ? 180 : lon;
      if (x < west || x > east || lat < south || lat > north) continue;
      if (inPart(entry, x, lat, holesOnly)) yield { ...entry.label };
    }
  };
}

export function createMarineLabelMatcher(areas: MarineArea[]) {
  const lookup = createMarineLabelLookup(areas);
  return (lat: number, lon: number): GlobalMarineLabel | undefined => lookup(lat, lon).next().value;
}

function labelParts(area: typeof catalogue.areas[number]) {
  return area.parts.map(({ bounds, ringRanges }) => ({
    bounds,
    rings: ringRanges.flatMap(([pack, start, end]) => marineRingPacks[pack].slice(start, end)),
  }));
}

export function marineLabelParts(id: string) {
  const area = catalogue.areas.find(entry => entry.id === id);
  if (!area) throw new Error(`Missing marine label: ${id}`);
  return labelParts(area);
}

let lookup: ReturnType<typeof createMarineLabelLookup>;
function marineLabels() {
  return lookup ??= createMarineLabelLookup(catalogue.areas.map(area => ({
    ...area, parts: labelParts(area),
  })));
}

export function matchGlobalMarineLabel(lat: number, lon: number) {
  return marineLabels()(lat, lon).next().value;
}

/** A fine island exclusion can be smaller than a pixel of the ocean mask. */
export function inMarineLabelHole(lat: number, lon: number) {
  return Boolean(marineLabels()(lat, lon, true).next().value);
}

/** Searchable catalogue entries, independent of the two-character issuance-prefix registry. */
export function globalMarineLabelRegistryEntries() {
  return catalogue.areas.map(({ id, name, representative: [lon, lat] }) => ({
    id, name, lat, lon, type: 'Marine label' as const, prefix: '', area: '',
  }));
}
