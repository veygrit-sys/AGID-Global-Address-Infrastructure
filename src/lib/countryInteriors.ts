import { haversineDistanceMeters, type PostalContextPosition } from './postalContextSpatial';
import index from '../data/country-interiors/index.json';
import northPolar from '../data/country-interiors/rows-0.json';
import northTemperate from '../data/country-interiors/rows-1.json';
import northTropical from '../data/country-interiors/rows-2.json';
import southTropical from '../data/country-interiors/rows-3.json';
import southTemperate from '../data/country-interiors/rows-4.json';
import southPolar from '../data/country-interiors/rows-5.json';

export const countryInteriorSource = {
  source: 'global-land-country-agreement',
  version: 'Natural Earth v5.1.2 + FieldMaps USGS/LSIB 2025-07-29 + GSHHG 2.3.7',
  attribution: 'Natural Earth. FieldMaps, U.S. Department of State and USGS. GSHHG © Paul Wessel and Walter H. F. Smith.',
};

const bands = [northPolar, northTemperate, northTropical, southTropical, southTemperate, southPolar];
const scale = index.cellsPerDegree;
const width = 360 * scale;
const height = 180 * scale;
const perBand = height / bands.length;
const rows = new Map<number, string>();

function decodedRow(y: number): string {
  const cached = rows.get(y);
  if (cached !== undefined) return cached;
  const row = atob(bands[Math.floor(y / perBand)][y % perBand]);
  if (rows.size >= 48) rows.delete(rows.keys().next().value!);
  rows.set(y, row);
  return row;
}

function runCountry(row: string, first: number, last: number): number {
  let low = 0, high = row.length / 3;
  while (low < high) {
    const mid = (low + high) >>> 1;
    const end = row.charCodeAt(3 * mid) * 256 + row.charCodeAt(3 * mid + 1);
    if (end <= first) low = mid + 1;
    else high = mid;
  }
  const offset = low * 3;
  if (offset === row.length) return 0;
  const end = row.charCodeAt(offset) * 256 + row.charCodeAt(offset + 1);
  return end > last ? row.charCodeAt(offset + 2) : 0;
}

function gridWindow([west, south, east, north]: readonly number[]) {
  return {
    first: Math.ceil((west + 180) * scale) - 1,
    last: Math.floor((east + 180) * scale),
    top: Math.max(0, Math.ceil((90 - north) * scale) - 1),
    bottom: Math.min(height - 1, Math.floor((90 - south) * scale)),
  };
}

function wrappedColumn(x: number) {
  return ((x % width) + width) % width;
}

/** A closed, unwrapped WGS84 bounding box must fit wholly within one evidenced country.
 * On a grid line both adjacent cells count. Gaps contain no evidence about ownership.
 */
export function certifiedLandCountry(bounds: readonly number[]): string | undefined {
  const { first, last, top, bottom } = gridWindow(bounds);
  if (last - first >= width || bottom - top >= 256) return;
  const left = wrappedColumn(first), right = wrappedColumn(last);
  let match = 0;
  for (let y = top; y <= bottom; y++) {
    const row = decodedRow(y);
    const code = runCountry(row, left, left <= right ? right : width - 1);
    if (!code || (match && code !== match)) return;
    if (left > right && runCountry(row, 0, right) !== code) return;
    match = code;
  }
  return index.codes[match] || undefined;
}

/** Each returned country has a certified dry-land sample inside the actual accuracy circle. */
export function reachedLandCountries(center: PostalContextPosition, radius: number, bounds: readonly number[]): string[] {
  const { first, last, top, bottom } = gridWindow(bounds);
  if ((last - first + 1) * (bottom - top + 1) > 16_384) return [];
  const hits = new Set<number>();
  for (let y = top; y <= bottom; y++) {
    const row = decodedRow(y);
    if (!row) continue;
    const lat = 90 - (y + 0.5) / scale;
    for (let x = first; x <= last; x++) {
      const column = wrappedColumn(x);
      const code = runCountry(row, column, column);
      if (code && !hits.has(code) && haversineDistanceMeters(center, [(x + 0.5) / scale - 180, lat]) <= radius) hits.add(code);
    }
  }
  return [...hits].map(code => index.codes[code]).sort();
}
