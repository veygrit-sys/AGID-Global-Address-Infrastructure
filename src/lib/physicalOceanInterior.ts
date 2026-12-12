import data from '../data/physicalOceanInterior.json';
import northRows from '../data/physical-ocean-interior/north-rows.json';
import southRows from '../data/physical-ocean-interior/south-rows.json';

export const physicalOceanInteriorSource = {
  source: 'natural-earth-ocean-interiors',
  version: 'Natural Earth v5.1.2 distribution; ocean 5.1.1 and minor islands 4.1.0',
  attribution: 'Made with Natural Earth. Public domain (1:10 million).',
};

function upperBound(values: number[], target: number) {
  let low = 0, high = values.length;
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    if (values[mid] <= target) low = mid + 1;
    else high = mid;
  }
  return low;
}

const rowCache = new Map<string, number[]>();

function runEdges(encoded: string) {
  const hit = rowCache.get(encoded);
  if (hit) return hit;
  const bytes = atob(encoded);
  const edges: number[] = [];
  let position = 0, end = 0;
  while (position < bytes.length) {
    let value = 0, shift = 0, byte = 0;
    do {
      byte = bytes.charCodeAt(position++);
      value += (byte & 127) * 2 ** shift;
      shift += 7;
    } while ((byte & 128) !== 0);
    end += value;
    edges.push(end);
  }
  if (rowCache.size >= 96) rowCache.clear();
  rowCache.set(encoded, edges);
  return edges;
}

/** True only inside an eroded physical-ocean cell. False carries no evidence of land.
 * Apply only to otherwise unresolved/coarse points; regional and island evidence take priority. */
export function isPhysicalOceanInterior(lat: number, longitude: number, labelId?: string) {
  if (!Number.isFinite(lat) || Math.abs(lat) >= 90 || !Number.isFinite(longitude)) return false;
  const lon = ((longitude % 360) + 540) % 360 - 180;
  for (const grid of data.grids) {
    if ('requiredLabel' in grid && grid.requiredLabel !== labelId) continue;
    const [west, south, east, north] = grid.bounds;
    if (lon < west || lon >= east || lat <= south || lat > north) continue;
    const y = Math.floor((north - lat) * grid.scale);
    const x = Math.floor((lon - west) * grid.scale);
    const row = upperBound(grid.rowStarts, y) - 1;
    const encoded = grid.rowRuns?.[row] ?? (row < northRows.length
      ? northRows[row] : southRows[row - northRows.length]);
    const edges = runEdges(encoded);
    return upperBound(edges, x) % 2 === 1;
  }
  return false;
}
