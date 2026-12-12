import assert from 'node:assert/strict';
import test from 'node:test';
import { createMarineLabelMatcher, globalMarineLabelRegistryEntries, matchGlobalMarineLabel } from './globalMarineLabels';

function rectangle(west: number, south: number, east: number, north: number) {
  return [[west, south], [east, south], [east, north], [west, north], [west, south]];
}

function part(bounds: number[], ...rings: number[][][]) {
  return { bounds, rings };
}

const outer = rectangle(0, 0, 8, 8);
const hole = rectangle(2, 2, 4, 4);
const bay = { id: 'bay', source: 'test', name: 'Bay', parts: [part([0, 0, 8, 8], outer, hole)] };

test('raster index retains shell edges and excludes holes and their edges', () => {
  const match = createMarineLabelMatcher([bay]);
  assert.equal(match(0, 6)?.id, 'bay');
  assert.equal(match(1, 3)?.id, 'bay');
  assert.equal(match(3, 3), undefined);
  assert.equal(match(3, 4), undefined);
  assert.equal(match(7, 9), undefined);
});

test('narrower polygons precede larger overlapping regions, with a stable ID tie-break', () => {
  // Both have the same bounds. The triangular feature has a smaller actual footprint.
  const inlet = { id: 'inlet', source: 'test', name: 'Inlet', parts: [
    part([0, 0, 8, 8], [[0, 0], [8, 0], [0, 8], [0, 0]]),
  ] };
  const duplicate = { ...inlet, id: 'z-inlet' };
  for (const areas of [[bay, duplicate, inlet], [inlet, bay, duplicate]]) {
    const match = createMarineLabelMatcher(areas);
    assert.equal(match(1, 1)?.id, 'inlet');
    assert.equal(match(7, 7)?.id, 'bay');
  }
});

test('split polygons include both sides of the antimeridian without covering Greenwich', () => {
  const split = { ...bay, parts: [
    part([178, -3, 180, 3], rectangle(178, -3, 180, 3)),
    part([-180, -3, -179, 3], rectangle(-180, -3, -179, 3)),
  ] };
  const match = createMarineLabelMatcher([split]);
  for (const lon of [179, -179.5, 180, -180, 540]) assert.equal(match(0, lon)?.id, 'bay');
  assert.equal(match(0, 0), undefined);
  assert.equal(match(0, Infinity), undefined);
  assert.equal(match(91, 0), undefined);
  assert.equal(createMarineLabelMatcher([{ ...bay, parts: [split.parts[0]] }])(0, -180)?.id, 'bay');
});

test('large polygons retain each island hole on and across latitude-band boundaries', () => {
  const islands = Array.from({ length: 70 }, (_, i) => rectangle(1, i + 0.25, 2, i + 0.75));
  const archipelago = { ...bay, parts: [part([0, 0, 4, 70], rectangle(0, 0, 4, 70), ...islands)] };
  const match = createMarineLabelMatcher([archipelago]);
  for (let i = 0; i < 70; i++) {
    assert.equal(match(i + 0.5, 1.5), undefined);
    assert.equal(match(i + 0.25, 1.5), undefined);
    assert.equal(match(i + 0.125, 1.5)?.id, 'bay');
  }
  assert.equal(match(42, 0)?.id, 'bay');
});

test('bundled names cover open water in Chesapeake Bay', () => {
  assert.equal(matchGlobalMarineLabel(37.5, -76.12)?.name, 'Chesapeake Bay');
});

test('registry entries expose representative coordinates without claiming a wire prefix', () => {
  const entries = globalMarineLabelRegistryEntries();
  assert.ok(entries.some(entry => entry.name === 'Chesapeake Bay'));
  assert.equal(new Set(entries.map(entry => entry.id)).size, entries.length);
  for (const entry of entries) {
    assert.equal(entry.type, 'Marine label');
    assert.equal(entry.prefix, '');
    assert.ok(Number.isFinite(entry.lat) && Math.abs(entry.lat) <= 90);
    assert.ok(Number.isFinite(entry.lon) && Math.abs(entry.lon) <= 180);
    assert.equal(matchGlobalMarineLabel(entry.lat, entry.lon)?.id, entry.id, entry.name);
  }
});
