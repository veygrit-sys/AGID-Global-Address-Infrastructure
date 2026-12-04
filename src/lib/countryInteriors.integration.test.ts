import assert from 'node:assert/strict';
import { test } from 'node:test';
import { encodeAGID, getAGIDCellKey, toAGID16 } from './agid';
import { resolveAgidLocal, type AgidLocalResolverInput } from './agidLocalResolver';
import { certifiedLandCountry, countryInteriorSource } from './countryInteriors';
import { assessAgidGeography, confirmedGeographicCountry } from './geographicAssessment';
import { confirmedSelectionCountry, decodeAgidToResult, deviceAgidSelection } from './agidSelection';
import { buildRegisteredAddressRecord } from './registeredAddressQr';
import { resolveAddressSystem } from './addressResolutionSystem';

async function addressChoice(input: AgidLocalResolverInput) {
  let chosen: string | undefined;
  const result = await resolveAgidLocal({ ...input, addressFormatResolver: async code => { chosen = code; return null; } });
  return { chosen, result };
}

test('source agreement fills inland gaps in Asia, the Americas and Australia for both pin and cell', () => {
  for (const [lat, lon, country] of [
    [43.25, 76.95, 'KZ'], [-23.55, -46.63, 'BR'], [39.74, -104.99, 'US'],
    [-35.285, 149.13, 'AU'], [47.91, 106.91, 'MN'],
  ] as const) {
    const id = encodeAGID(lat, lon);
    assert.equal(id.prefix, country);
    for (const input of [{ kind: 'pin', lat, lon }, { kind: 'cell', id: id.id }] as const) {
      const result = assessAgidGeography(input);
      assert.equal(confirmedGeographicCountry(result), country);
      assert.equal(result.surface, 'land');
      assert.ok(result.sources.some(source => source.source === countryInteriorSource.source));
      assert.equal(result.deliveryRegion, null);
    }
  }
});

test('an accuracy circle crossing the US–Canada border can report both observed countries', async () => {
  const coords = { lat: 48.98, lon: -105 };
  const narrow = assessAgidGeography({ kind: 'pin', ...coords, method: 'device', accuracyMeters: 100 });
  assert.equal(confirmedGeographicCountry(narrow), 'US');
  const wide = assessAgidGeography({ kind: 'pin', ...coords, method: 'device', accuracyMeters: 12_000 });
  assert.deepEqual(wide.regionCandidates, ['CA', 'US']);
  assert.equal(wide.status, 'needs-confirmation');
  assert.equal(confirmedGeographicCountry(wide), undefined);
  assert.equal(confirmedSelectionCountry(deviceAgidSelection({ latitude: coords.lat, longitude: coords.lon, accuracy: 12_000 })), '');
  const expanded = assessAgidGeography({ kind: 'pin', ...coords, accuracyMeters: 100 }, { boundaryAllowanceMeters: 11_900 });
  assert.deepEqual(expanded.regionCandidates, wide.regionCandidates);
  for (const coordinates of [{ ...coords, accuracyMeters: 12_000 }, { ...coords, method: 'device' as const }]) {
    const { chosen, result } = await addressChoice({ coordinates, apiAddress: { country_code: 'US' } });
    assert.equal(chosen, undefined);
    assert.equal(result.status, 'partial');
    assert.ok(result.actions.includes('ask-user-to-confirm'));
  }
});

test('a single historical cell keeps its wire ID while address lookup can correct its country', async () => {
  const issued = encodeAGID(43.25, 76.95);
  const old = 'KG' + issued.hash;
  for (const query of [old, toAGID16(old)!]) {
    assert.equal(getAGIDCellKey(query), getAGIDCellKey(issued.id));
    const { chosen, result } = await addressChoice({ query, apiAddress: { country_code: 'KG', country: 'Kyrgyzstan' } });
    assert.equal(result.agidId, query);
    assert.equal(confirmedSelectionCountry(decodeAgidToResult(query)!), 'KZ');
    assert.equal(result.geography?.footprint.kind, 'cell');
    assert.equal(chosen, 'KZ');
    const generic = await resolveAddressSystem({ agid: query });
    assert.equal(generic.decodedAgid?.prefix, 'KG');
    assert.equal(generic.verification.country.resolved, 'KZ');
    const withSavedPin = await resolveAddressSystem({ agid: query, lat: 43.25, lon: 76.95 });
    assert.equal(withSavedPin.agid?.id, query);
    assert.equal(withSavedPin.verification.country.resolved, 'KZ');
  }
});

test('recipient-selected delivery country takes precedence over the map and geocoder', async () => {
  const coordinates = { lat: 43.25, lon: 76.95 };
  const apiAddress = { country_code: 'KG', country: 'Kyrgyzstan' };
  const record = buildRegisteredAddressRecord({ country: 'FR' }, { agid: encodeAGID(coordinates.lat, coordinates.lon).id, coords: coordinates });
  const saved = await addressChoice({ record, apiAddress });
  assert.equal(saved.chosen, 'FR');
  assert.equal(saved.result.registeredAddress?.country, 'FR');
  assert.equal(confirmedGeographicCountry(saved.result.geography), 'KZ');
  assert.equal((await addressChoice({ record, apiAddress, countryCode: 'JP' })).chosen, 'JP');
});

test('data gaps, water, disputed areas and wrapped longitudes do not create a delivery country', async () => {
  for (const [lat, lon] of [[-40, -140], [-1, 33.1], [31.88, 35.19], [34.2, 76], [49, -105]]) {
    assert.equal(certifiedLandCountry([lon, lat, lon, lat]), undefined);
    const { chosen, result } = await addressChoice({ coordinates: { lat, lon }, apiAddress: { country_code: 'US' } });
    assert.equal(chosen, undefined);
    assert.equal(result.geography?.deliveryRegion, null);
  }
  assert.equal(certifiedLandCountry([255.01, 39.74, 255.01, 39.74]), 'US');
  assert.equal(certifiedLandCountry([179.99, 1, 180.01, 1]), undefined);
  assert.equal(certifiedLandCountry([-180, -90, 180, 90]), undefined);
});
