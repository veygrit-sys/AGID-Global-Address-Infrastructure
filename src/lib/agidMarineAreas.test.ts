import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { decodeAgidToResult, getAgidCoordinates, restoreAgidSelection } from './agidSelection';
import { displayAGID, looksLikeSeaReference, parseSeaFields, seaCodeRegistryEntries, seaReference, selectSeaCode } from './seaReference';
import { createMarineLabelLookup } from './globalMarineLabels';
import routingParents from '../data/marineRoutingParents.json';
import registeredPrefixes from '../data/namedSeaPrefixes.json';
import { decodeAGID, decodeSeaReference, encodeAGID, encodeAGID16, generateFullSeaRegistry, getAGIDCellKey, getRegionInfo, normalizeAGIDCode } from './agid';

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
    const pin = encodeAGID(lat, lon);
    assert.equal(pin.marineArea, undefined, `${lat}, ${lon}`);
    assert.equal(pin.seaReference, undefined, `${lat}, ${lon}`);
    assert.equal(decodeSeaReference(pin.hash), null);
    assert.equal(displayAGID(pin), pin.id);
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

test('each issued code round-trips from its own representative point and keeps the original cell', () => {
  const csv = readFileSync(new URL('../../data/marine-registry/issued_codes_20261213.csv', import.meta.url), 'utf8');
  const issued = csv.trim().split(/\r?\n/).slice(1).map(line => line.split(',')[0]);
  const controls = seaCodeRegistryEntries();
  assert.deepEqual(controls.map(item => item.seaCode).sort(), issued.sort());
  for (const { lat, lon, seaCode: code } of controls) {
    const pin = encodeAGID(lat, lon);
    const text = displayAGID(pin);
    assert.equal(text, pin.hash + ' / ' + code);
    assert.equal(pin.isSea, true);
    const cell = decodeSeaReference(text);
    assert.ok(cell);
    assert.equal(cell.coordinateSource, 'cell');
    assert.equal(displayAGID(cell), text);
    assert.equal(getAGIDCellKey(text), getAGIDCellKey(pin.id));
    assert.equal(getAGIDCellKey(text), getAGIDCellKey(encodeAGID16(lat, lon).id));
    assert.equal(normalizeAGIDCode(text), null);
  }
});

test('marine input requires a valid ocean position and a matching code, independently of legacy AGID16', () => {
  const expected = '0GRP5EKET3 / 1S0001';
  const pin = encodeAGID(57, 3);
  assert.equal(displayAGID(pin), expected);
  assert.equal(pin.id, '7D0GRP5EKET3');
  const selected = decodeAgidToResult(' 0grp5eket3/1s0001 ');
  assert.ok(selected);
  assert.equal(displayAGID(selected), expected);
  assert.equal(decodeAGID(expected)?.prefix, '');
  const saved = restoreAgidSelection(selected);
  assert.ok(saved);
  assert.equal(displayAGID(saved), expected);
  assert.deepEqual(getAgidCoordinates(saved), { lat: selected.lat, lon: selected.lon });
  assert.equal(normalizeAGIDCode('JP05AV8TJGHD1MEQ'), 'JP05AV8TJGHD1MEQ');
  assert.equal(decodeSeaReference(encodeAGID16(57, 3).id), null);
  for (const input of [
    '0GRP5EKET3 / 0S0001', '0GRP5EKET3 / 1S9999', '0GRP5EKET / 1S0001', '0GRP5EKET3 / 1S01', '0GRP5EKET3 /',
    '0GRP5EKET31S0001', '0GRP5EKET3 1S0001', '0GRP5EKET3/1S0001/1S0002',
    '0GRP5EKETI / 1S0001', '0ZZZZZZZZZ / 1S0001', '05AV8TJGHD / 1S0001',
  ]) {
    assert.ok(looksLikeSeaReference(input));
    assert.equal(decodeSeaReference(input), null, input);
    assert.equal(decodeAGID(input), null, input);
  }
  assert.equal(parseSeaFields('0R00000000'), null); // first cell of the nonexistent seventh face
  assert.equal(parseSeaFields('0QZZZZZZZZ')?.packed, 6n * 2n ** 42n - 1n);
});

test('unknown areas and explicitly bare positions do not invent a sea code', () => {
  const offshore = encodeAGID(0, -150);
  assert.equal(displayAGID(offshore), '06XH7C9V2E');
  assert.equal(decodeSeaReference(offshore.hash)?.seaReference?.seaCode, null);
  assert.equal(decodeSeaReference(offshore.hash + ' / 1S0001'), null);
  const bare = decodeAgidToResult('0GRP5EKET3');
  assert.ok(bare?.seaReference);
  assert.equal(displayAGID(bare), '0GRP5EKET3');
  assert.equal(bare.seaReference.candidates[0]?.code, '1S0001');
  assert.equal(restoreAgidSelection(bare)?.seaReference?.text, '0GRP5EKET3');
  assert.equal(displayAGID(encodeAGID(56, -180)), '0JY00KRM03 / 0S0004');
  assert.equal(displayAGID(encodeAGID(56, 180)), displayAGID(encodeAGID(56, -180)));
});

test('overlapping features with an identical name stay selectable by code', () => {
  const lookup = createMarineLabelLookup(['1S0001', '1S0002'].map(id => ({
    id, name: 'Test Sea', source: 'synthetic',
    parts: [{ bounds: [1, 56, 4, 58], rings: [[[1, 56], [1, 58], [4, 58], [4, 56], [1, 56]]] }],
  })));
  const choices = Array.from(lookup(57, 3), a => ({ code: a.id, name: a.name }));
  assert.equal(choices.length, 2);
  const reference = seaReference('0GRP5EKET3', choices);
  assert.equal(reference.text, reference.position);
  assert.equal(selectSeaCode(reference, '1S0002')?.text, '0GRP5EKET3 / 1S0002');
  assert.equal(selectSeaCode(reference, '1S0003'), null);
  assert.equal(reference.seaCode, null);
});
