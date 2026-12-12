import assert from 'node:assert/strict';
import test from 'node:test';
import routingParents from '../data/marineRoutingParents.json';
import registeredPrefixes from '../data/namedSeaPrefixes.json';
import { decodeAGID, encodeAGID, encodeAGID16, generateFullSeaRegistry, getRegionInfo } from './agid';

test('published cells keep their wire prefix and acquire a geographic name at a water point', () => {
  // NOAA GML station DRP, aboard ships crossing Drake Passage.
  const pin = encodeAGID(-59, -64.69);
  const checked = encodeAGID16(-59, -64.69);
  assert.equal(pin.marineArea?.name, 'Drake Passage');
  assert.equal(pin.isSea, true);
  assert.equal(pin.regionCode, 'SATL');
  assert.ok(checked.id.startsWith(pin.id));
  assert.deepEqual(checked.marineArea, pin.marineArea);
  assert.deepEqual(decodeAGID(checked.id), decodeAGID(pin.id));
  const returned = getRegionInfo(-59, -64.69);
  returned.marineArea!.name = 'edited copy';
  assert.equal(getRegionInfo(-59, -64.69).marineArea?.name, 'Drake Passage');
});

test('water names do not extend to islands, neighbouring land, or inland water', () => {
  const dryOrInland = [
    [65.745256, -168.925760], // Little Diomede, USGS
    [-6.1009, 105.4233],     // Krakatau, Smithsonian
    [-22.80801, -43.219729],  // Ilha do Governador, Guanabara Bay
    [41.0095, 28.9801],      // Historic peninsula, Istanbul
    [35.6812, 139.7671],     // Tokyo Station
    [43.6, -77.8],           // Lake Ontario
  ];
  for (const [lat, lon] of dryOrInland) {
    assert.equal(encodeAGID(lat, lon).marineArea, undefined, `${lat}, ${lon}`);
  }
});

test('catalogue distinguishes descriptive marine names from assigned two-character prefixes', () => {
  const registry = generateFullSeaRegistry();
  const bay = registry.find(row => row.name === 'Guanabara Bay');
  assert.equal(bay?.type, 'Marine label');
  assert.equal(bay?.prefix, '');
  assert.equal(registry.find(row => row.id === 'TASM')?.prefix, '7F');
});

test('each catalogue representative resolves through the real 12- and 16-character issuers', () => {
  const entries = generateFullSeaRegistry().filter(row => row.type === 'Marine label');
  const parents: Record<string, string> = routingParents;
  const prefixes: Record<string, string> = registeredPrefixes;
  assert.deepEqual(new Set(Object.keys(parents)), new Set(entries.map(entry => entry.id)));
  for (const area of entries) {
    assert.ok(prefixes[parents[area.id]], area.name);
    const pin = encodeAGID(area.lat, area.lon);
    const checked = encodeAGID16(area.lat, area.lon);
    assert.equal(pin.isSea, true, area.name);
    assert.equal(pin.marineArea?.id, area.id, area.name);
    if (pin.waterMatch?.source === 'natural-earth-ocean-interiors') {
      assert.equal(pin.prefix, prefixes[parents[area.id]], area.name);
      assert.equal(pin.regionCode, parents[area.id], area.name);
    }
    assert.equal(checked.marineArea?.id, area.id, area.name);
    assert.ok(checked.id.startsWith(pin.id), area.name);
    assert.equal(decodeAGID(checked.id)?.qy, pin.qy, area.name);
  }
});

test('newly confirmed ocean points get the registered routing region on the correct coast', () => {
  assert.equal(encodeAGID(38.556, -76.415).regionCode, 'NATL'); // Chesapeake Bay
  assert.equal(encodeAGID(-14, 138).regionCode, 'ARAF');         // Gulf of Carpentaria
});
