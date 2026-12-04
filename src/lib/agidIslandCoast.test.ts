import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mayHaveReviewedGeography } from './reviewedGeographyCoverage';
import { encodeAGID, encodeAGID16, getRegionInfo } from './agid';
import { hasCountryMapUnit, hasReviewedCoastalCoverage, matchCountryMapUnits, matchReviewedCoastalWater } from './countryMapUnits';

const mapUnits = 'natural-earth-10m-admin-0-map-units';
const ocean = 'natural-earth-10m-ocean';
const version = 'natural-earth-vector v5.1.2';

test('Taveuni is continuous through the cartographic cut but actual shoreline edges remain boundaries', () => {
  for (const lon of [179.98, 179.999999, 180, -180, -179.999999, -179.98]) {
    assert.deepEqual(matchCountryMapUnits(-16.85, lon), { source: mapUnits, version, relation: 'inside', codes: ['FJ'] });
    assert.equal(matchReviewedCoastalWater(-16.85, lon), undefined);
    const location = getRegionInfo(-16.85, lon);
    assert.equal(location.prefix, 'FJ');
    assert.equal(location.isSea, false);
  }
  for (const lon of [180, -180]) {
    assert.equal(matchCountryMapUnits(-16.785349, lon)?.relation, 'boundary');
    assert.equal(matchReviewedCoastalWater(-16.785349, lon), undefined);
    assert.deepEqual(matchReviewedCoastalWater(-16.6, lon), { source: ocean, version });
  }
});

test('coastal windows preserve dry land and nearby named waters through both issuers', () => {
  const samples = [
    { name: 'Tokyo waterfront city land', lat: 35.454, lon: 139.635, code: 'JP' },
    { name: 'Tokyo Bay water', lat: 35.35, lon: 139.76 },
    { name: 'Seto Inland Sea island land', lat: 34.234, lon: 133.035, code: 'JP' },
    { name: 'Seto Inland Sea water', lat: 34.2, lon: 133.5 },
    { name: 'Chichijima', lat: 27.076, lon: 142.213, code: 'JP' },
    { name: 'Water west of Chichijima', lat: 27, lon: 141.98 },
    { name: 'Hahajima', lat: 26.65, lon: 142.164, code: 'JP' },
    { name: 'Suva', lat: -18.1248, lon: 178.4501, code: 'FJ' },
    { name: 'Water east of Taveuni', lat: -16.85, lon: -179.70 },
  ];
  for (const { name, lat, lon, code } of samples) {
    for (const issue of [encodeAGID, encodeAGID16]) {
      const record = issue(lat, lon);
      assert.equal(record.isSea, !code, name);
      if (code) {
        assert.equal(record.prefix, code, name);
        assert.equal(record.mapUnitMatch?.source, mapUnits, name);
        assert.equal(record.waterMatch, undefined, name);
      } else {
        assert.deepEqual(record.waterMatch, { source: ocean, version }, name);
        assert.equal(record.mapUnitMatch, undefined, name);
      }
    }
  }
});

test('partial Japanese coverage neither suppresses the complete legacy region nor extrapolates water', () => {
  assert.equal(hasCountryMapUnit('JP'), false);
  assert.equal(hasCountryMapUnit('FJ'), true);
  assert.equal(hasReviewedCoastalCoverage('JP', 35.35, 139.76), true);
  assert.equal(hasReviewedCoastalCoverage('JP', 43.06, 141.35), false);
  assert.equal(matchCountryMapUnits(43.06, 141.35), undefined);
  assert.equal(matchReviewedCoastalWater(43.06, 141.35), undefined);
  assert.equal(getRegionInfo(43.06, 141.35).prefix, 'JP');
  assert.equal(matchReviewedCoastalWater(-16.85, 0), undefined);
});

test('coarse geography index retains overseas islands, both antimeridian sides and scoped overlays', () => {
  for (const [lat, lon] of [
    [-46.9, 37.75], [-16.85, -180], [-16.85, 179.99999999999997],
    [35.35, 139.76], [27, 141.98], [47.7, 8.68333], [22.533333, 114], [22.215834, 113.548975],
  ]) assert.equal(mayHaveReviewedGeography(lat, lon), true, `${lat},${lon}`);
  for (const [lat, lon] of [[48.85, 2.35], [0, 0], [0, 179.99999999999997]]) {
    assert.equal(mayHaveReviewedGeography(lat, lon), false, `${lat},${lon}`);
  }
});

test('Caribbean and Pacific island pins and inter-island waters through both issuers', () => {
  const land = [
    ['Saint Martin', 18.06, -63.075, 'MF'], ['Sint Maarten', 18.028, -63.045, 'SX'],
    ['Anguilla', 18.215, -63.055, 'AI'], ['Saint Barthelemy', 17.905, -62.832, 'BL'],
    ['Tortola', 18.43, -64.63, 'VG'], ['Saint Thomas', 18.35, -64.94, 'VI'],
    ['Guam', 13.46, 144.75, 'GU'], ['Rota', 14.15, 145.21, 'MP'],
    ['Saipan', 15.18, 145.75, 'MP'], ['Upolu', -13.92, -171.75, 'WS'],
    ['Tutuila', -14.32, -170.73, 'AS'],
  ] as const;
  const caribbeanWater = { source: 'europe-mediterranean-overseas-shorelines', version: 'GSHHG 2.3.7 + FieldMaps USGS/LSIB 2025-07-29' };
  const pacificWater = { source: ocean, version };
  const water = [
    ['Anguilla Channel', 18.15, -63.08, caribbeanWater], ['Saint Barthelemy Channel', 17.97, -62.91, caribbeanWater],
    ['Virgin Islands channel', 18.48, -64.44, caribbeanWater], ['Guam–Rota channel', 13.91, 145.02, pacificWater],
    ['Saipan Channel', 15.085, 145.65, pacificWater], ['Apolima Strait', -13.84, -172.14, pacificWater],
    ['Upolu–Tutuila passage', -14.1, -171.2, pacificWater],
  ] as const;
  for (const issue of [encodeAGID, encodeAGID16]) {
    for (const [name, lat, lon, code] of land) {
      const result = issue(lat, lon);
      assert.equal(result.regionCode, code, name);
      assert.equal(result.isSea, false, name);
      assert.deepEqual(result.mapUnitMatch?.codes, [code], name);
    }
    for (const [name, lat, lon, source] of water) {
      const result = issue(lat, lon);
      assert.equal(result.isSea, true, name);
      assert.equal(result.waterMatch?.source, source.source, name);
      assert.equal(result.waterMatch?.version, source.version, name);
      assert.equal(result.mapUnitMatch, undefined, name);
    }
  }
});
