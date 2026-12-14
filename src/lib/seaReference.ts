import catalogue from '../data/seaCodeAreas.json';
import { createMarineLabelLookup, marineLabelParts } from './globalMarineLabels';
import { parseAGIDPosition } from './agid16';

export interface SeaReference {
  position: string;
  seaCode: string | null;
  text: string;
  candidates: { code: string; name: string }[];
}

export function seaCodeRegistryEntries() {
  return catalogue.areas.map(({ id, name, geonamesId, ocean, lat, lon }) => ({
    id: 'GeoNames ' + geonamesId, name, seaCode: id, prefix: '', area: ocean, lat, lon,
    type: 'Sea code' as const,
  }));
}

let lookup: ReturnType<typeof createMarineLabelLookup>;

export function seaCodeCandidates(lat: number, lon: number): SeaReference['candidates'] {
  lookup ??= createMarineLabelLookup(catalogue.areas.map(area => ({
    ...area, parts: area.parts.length ? area.parts : marineLabelParts(area.featureId),
  })));
  const matches = new Map<string, string>();
  for (const { id, name } of lookup(lat, lon)) matches.set(id, name);
  return Array.from(matches, ([code, name]) => ({ code, name }));
}

/** Keep the ten position characters usable even when the area is unknown or ambiguous. */
export function seaReference(position: string, candidates: SeaReference['candidates']): SeaReference {
  const reference = { position, seaCode: null, text: position, candidates };
  if (candidates.length !== 1) return reference;
  return selectSeaCode(reference, candidates[0].code) ?? reference;
}

export function selectSeaCode(reference: SeaReference, code: string | null): SeaReference | null {
  if (code !== null && !reference.candidates.some(item => item.code === code)) return null;
  const text = code ? reference.position + ' / ' + code : reference.position;
  return { ...reference, seaCode: code, text };
}

// Reserve the slash. Plain 16-character strings must pass the original version and CRC checks.
export function parseSeaFields(value: unknown) {
  if (typeof value !== 'string') return null;
  const match = /^([A-Za-z0-9]{10})(?: *\/ *([A-Za-z0-9]{6}))?$/.exec(value.trim());
  if (!match) return null;
  const position = match[1].toUpperCase();
  const packed = parseAGIDPosition(position);
  if (packed === null) return null;
  return { packed, position, seaCode: match[2]?.toUpperCase() ?? null };
}

/** Keep malformed marine input out of external address searches. */
export function looksLikeSeaReference(value: string) {
  const input = value.trim();
  return /^0[0-9A-Za-z]{9}(?: *[0-9A-Za-z]{6})?$/.test(input)
    || /^(?:0[0-9A-Za-z]{7,11}|[0-9A-Za-z]{10})\s*[/／]/.test(input);
}

export function displayAGID(result: { id: string; seaReference?: SeaReference }) {
  return result.seaReference?.text ?? result.id;
}
