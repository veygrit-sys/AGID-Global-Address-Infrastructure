import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { encodeAGID } from '../src/lib/agid';
import { resolveAgidLocal } from '../src/lib/agidLocalResolver';
import { assessAgidGeography } from '../src/lib/geographicAssessment';

type Place = { expected: string; name: string; lat: number; lon: number };

function fixture(name: string, sha: string) {
  const data = readFileSync(new URL('./data/country-interiors/' + name, import.meta.url));
  assert.equal(createHash('sha256').update(data).digest('hex'), sha);
  return data.toString().split('\n').filter(row => row && !row.startsWith('#')).map(row => row.split('\t'));
}

function degrees(value: string, width: number) {
  const n = value.slice(1);
  const angle = Number(n.slice(0, width)) + Number(n.slice(width, width + 2)) / 60 + Number(n.slice(width + 2)) / 3600;
  return value[0] === '-' ? -angle : angle;
}

const timezonePlaces = fixture('zone-2026c.tab', '7cc78ea166261b3dedf951cdd721051460851e6fcd96c12b8e3194cf25677f21')
  .map(([expected, position, name]) => {
    const match = /^([+-]\d{4}(?:\d{2})?)([+-]\d{5}(?:\d{2})?)$/.exec(position);
    assert.ok(match, position);
    return { expected, name, lat: degrees(match[1], 2), lon: degrees(match[2], 3) };
  });
const allAirports = fixture('airports.tsv', '5e57d6478026fd36e1f37edeb1d8371a26aecdbf368e685d064a2bd0bd78a212')
  .map(([expected, name, lat, lon]) => ({ expected, name, lat: Number(lat), lon: Number(lon) }));

// Rank identifiers before consulting the geographic result. This provides a
// country-balanced subset even though larger countries have many more airports.
const selected = new Map<string, { place: Place; rank: string }>();
for (const place of allAirports) {
  const rank = createHash('sha256').update(place.name).digest('hex');
  const previous = selected.get(place.expected);
  if (!previous || rank < previous.rank) selected.set(place.expected, { place, rank });
}
const airports = Array.from(selected.values(), item => item.place);

async function audit(dataset: string, places: Place[]) {
  const summary = {
    pin: { correct: 0, different: 0, withheld: 0 },
    cell: { correct: 0, different: 0, withheld: 0 },
    addressFormat: { correct: 0, different: 0, withheld: 0 },
  };
  const differences: string[] = [];
  function count(key: keyof typeof summary, place: Place, actual?: string) {
    const result = !actual ? 'withheld' : actual === place.expected ? 'correct' : 'different';
    summary[key][result]++;
    if (result === 'different') differences.push([key, place.name, place.expected, actual].join('/'));
  }
  for (const place of places) {
    const { lat, lon } = place;
    const id = encodeAGID(lat, lon).id;
    for (const key of ['pin', 'cell'] as const) {
      const assessment = assessAgidGeography(key === 'pin' ? { kind: key, lat, lon } : { kind: key, id });
      const single = assessment.status === 'mapped' && assessment.surface === 'land' && assessment.regionCandidates.length === 1;
      count(key, place, single ? assessment.regionCandidates[0] : undefined);
    }
    let format: string | undefined;
    await resolveAgidLocal({ coordinates: { lat, lon }, addressFormatResolver: async code => { format = code; return null; } });
    count('addressFormat', place, format);
  }
  console.log(JSON.stringify({ dataset, places: places.length, countriesAndTerritories: new Set(places.map(p => p.expected)).size,
    ...summary, differences }, null, 2));
  return { summary, differences };
}

async function run() {
  for (const [dataset, places, minimum] of [
    ['IANA tzdb 2026c', timezonePlaces, { pin: 285, cell: 283, addressFormat: 289 }],
    ['OurAirports scheduled airport holdout', airports, { pin: 188, cell: 188, addressFormat: 191 }],
  ] as const) {
    const { summary } = await audit(dataset, places);
    for (const key of ['pin', 'cell', 'addressFormat'] as const) {
      assert.equal(summary[key].different, 0, dataset + ' ' + key + ' country mismatch');
      assert.ok(summary[key].correct >= minimum[key], dataset + ' ' + key + ' coverage regression');
    }
  }
  const { summary, differences } = await audit('OurAirports all eligible scheduled airports', allAirports);
  // Keep the directory's original values in the report. These two airports
  // have a distinct ISO territory code and a sovereign code in OurAirports.
  const methods = ['pin', 'cell', 'addressFormat'] as const;
  assert.deepEqual(differences.sort(), methods.flatMap(key => [key + '/EFMA/FI/AX', key + '/ENSB/NO/SJ']).sort());
  const minimum = { pin: 2819, cell: 2790, addressFormat: 2876 };
  for (const key of methods) assert.ok(summary[key].correct >= minimum[key], 'All airports ' + key + ' coverage regression');

}
run().catch(error => { console.error(error); process.exitCode = 1; });
