import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

// An explicit local pack is required because the full-resolution edition is over 1 GB.
const [pack, python = 'python3'] = process.argv.slice(2);
if (!pack) throw new Error('Usage: node --import tsx scripts/verify-island-evidence-pack.ts PACK [PYTHON]');
const cli = fileURLToPath(new URL('./query-island-pack.ts', import.meta.url));
const lookup = (lat: number, lon: number) => JSON.parse(execFileSync(process.execPath,
  ['--import', 'tsx', cli, pack, String(lat), String(lon), '--python', python], { encoding: 'utf8' }));
const controls = [
  [4.88, 114.93, 'BN', 'gshhg:9'], [1.55, 110.35, 'MY', 'gshhg:9'], [-0.48, 117.13, 'ID', 'gshhg:9'],
  [45.85, -82.18, 'CA', 'gshhg:187164'], [45.78, -81.97, null], [71, -40, 'GL', 'gshhg:7'],
  [-16.85, 180, 'FJ'], [-16.85, -180, 'FJ'], [-17.0593091, -179.0205836, 'FJ', 'fieldmaps-20250729:160910'],
  [-48.945774, -75.45762053457514, 'CL'], // GSHHG/FieldMaps gap with positive bundled island evidence
  [69.2804165, -133.95786937131547, 'CA', 'gshhg:8361'],
  [32.7145415, 130.6160601592332, 'JP', 'gshhg:87717'],
  [82.76075, -67.13636713524467, 'CA', 'gshhg:18608'],
  [82.7517558, -67.24109433333334, 'unresolved', 'gshhg:18608'],
  [39.245389, 141.9685004390244, 'JP', 'gshhg:92768'],
  [39.2447332, 141.96655346666665, 'unresolved', 'gshhg:92768'],
  [18.19299444, -87.88635972, 'MX', 'gshhg:6815'],
  [18.188, -87.88240989966037, 'unresolved', 'gshhg:6815'],
  [13.172639, -87.685348, 'SV'], // Meanguerita
  [13.274, -87.633, 'HN'],       // El Tigre
  [16.93, -89.8913, 'GT'],       // Flores
  [17.55545726, -88.07182279, 'BZ'], // St George’s Caye
  [13.222, -87.672, null],       // Open water between the islands in the Gulf of Fonseca
  [16.932, -89.897, null],       // Lake Petén Itzá near Flores
  [17.8823114, -66.5328699, 'PR'], // Morrillito satellite of Caja de Muertos
  [18.378, -64.741, null],          // The Narrows remains open water
  [19.6641069, -80.0628931, 'KY'], // Owen Island, Cayman Islands
  [21.3293932, -71.2001844, 'TC'], // Salt Cay
  [17.918875, -76.8201212, 'JM'],   // Lime Cay
  [19.666952, -80.065412, null],   // Little Cayman channel
  [13.238083, 144.651734, 'GU'],    // Cocos Island, Guam
  [15.241543, 145.712561, 'MP'],   // Mañagaha, Northern Mariana Islands
  [-14.283748, -170.553323, 'AS'], // Aunuʻu, American Samoa
  [28.207, -177.3291, 'UM'],       // Eastern Island, Midway
  [28.22, -177.367, null],         // Midway lagoon
  [18.37009, -64.75672, 'VI'],    // Whistling Cay, on the US side of The Narrows
  [18.38629, -64.74039, 'VG'],    // Great Thatch, British Virgin Islands
  [17.9588744, -62.90400726, 'BL'], // Île Fourchue, Saint-Barthélemy
  [18.10616363, -63.0147317, 'MF'], // Îlet Pinel, Saint-Martin
  [16.1701488, -61.109068, 'GP'],  // Terre-de-Bas, Petite Terre
  [24.62758, -82.87316, 'US'],      // Fort Jefferson, Garden Key
  [47.06332841, -90.72800654, 'US'], // NPS Devils Island campsite
  [65.7522073, -168.9407223, 'US'], // Little Diomede
  [65.7685158, -169.0380898, 'RU'], // Big Diomede
  [65.761, -168.976, null],         // Bering Strait between the islands
  [12.5215428, -61.3843048, 'GD'], // Petite Martinique, Grenada
  [12.53, -61.3837, null],          // Grenada–Saint Vincent island channel
  [21.39172, -157.69887, 'US'],     // Moku Nui, Hawaiʻi
  [21.3896, -157.6982, null],       // Mokulua channel
  [40.694, -74.042, null],           // Upper New York Bay
  [52.107074, -79.24281, 'CA'],    // Wolf Islet, James Bay
  [56.514832, -78.783753, null],    // Hudson Bay off Twin Cairns Island
  [75.8412, -78.827, 'CA'],        // Princess Charlotte Monument, Nunavut
  [76.321, -97.522, null],          // Open channel between the Cheyne Islands
  [52.576811, -131.440682, 'CA'],  // Hotspring Island, Haida Gwaii
  [50.22057, -64.20602, 'CA'],     // Québec gazetteer point on Île aux Perroquets
  [46.784444, -56.149444, 'PM'],   // Île aux Marins, Saint-Pierre-et-Miquelon
  [44.45852, -75.83502, 'CA'], [44.4521, -75.8127, 'US'], // Ice and Dark islands
  [48.726194, -123.358875, null],  // Channel inside an earlier, less detailed survey
  [44.87665, -79.8374, null],      // Lake nested inside Little Beausoleil
  [-4.2226, -69.95922, 'unresolved'], // Santa Rosa settlement on the Amazon
  [5.2877, -52.590, 'GF'],             // Île Royale, French Guiana
  [-15.767, -69.6885, 'PE'],           // Taquile in Lake Titicaca
  [-16.032, -69.153, 'BO'],            // Isla del Sol in the same lake
  [-4.220, -69.9505, null],            // Amazon channel by Santa Rosa
  [-53.32, -68.6040, 'AR', undefined, ['AR', 'CL']], // East side of Isla Grande
  [-34.1796294, -58.2557995, 'UY', undefined, ['AR', 'UY']], // Timoteo Domínguez
  [-12.065, 34.736, 'MW'], [-12.02, 34.62, 'MW'], [-12.05, 34.685, null], // Lake Malawi
  [-5.24, 39.78, 'TZ'], [-13.32, 48.25, 'MG'], [3.55, 8.65, 'GQ'],
  [-12.71, 45.3, null], // Open sea off Mayotte
  [25.7445, 123.4745, 'JP'], [-51.794, -58.61, 'disputed'], [0, -140, null], [48.85, 2.35, null],
] as const;
for (const [lat, lon, expected, id, shared] of controls) {
  const result = lookup(lat, lon);
  assert.equal(result.deliveryRegion, null);
  if (expected === null) assert.equal(result.island, null);
  else if (expected === 'disputed') {
    assert.deepEqual(result.island.countryCodes, []);
    assert.deepEqual(result.island.claimantCodes, ['AR', 'GB']);
  } else if (expected === 'unresolved') {
    assert.equal(result.island.status, 'unresolved');
    assert.deepEqual(result.island.countryCodes, []);
  } else assert.deepEqual(result.island.countryCodes, [expected]);
  if (id) assert.equal(result.physicalIslandId, id);
  if (shared) assert.deepEqual(result.territorialTopology.sharedIslandCountryCodes, shared);
  if (id === 'gshhg:6815') {
    assert.equal(result.territorialTopology.landform, expected === 'MX' ? 'island' : 'unknown');
    assert.equal(result.territorialTopology.status, expected === 'MX' ? 'inside' : 'uncertain');
  }
  if (expected && ['VI', 'PR', 'GU', 'MP', 'AS', 'UM'].includes(expected)) assert.deepEqual(result.island.sovereignCodes, ['US']);
  if (expected === 'VG' || expected === 'KY' || expected === 'TC') assert.deepEqual(result.island.sovereignCodes, ['GB']);
  if (expected === 'BL' || expected === 'MF' || expected === 'GP') assert.deepEqual(result.island.sovereignCodes, ['FR']);
  if (expected === 'PM') assert.deepEqual(result.island.sovereignCodes, ['FR']);
  if (expected === 'GF') assert.deepEqual(result.island.sovereignCodes, ['FR']);
  if (expected === 'GL') assert.deepEqual(result.island.sovereignCodes, ['DK']);
  if (expected === 'CL') {
    assert.equal(result.island.source, 'natural-earth-global-island-map-units');
    assert.equal(result.physicalIslandId, undefined);
  }
  if (id === 'gshhg:8361' || (id === 'gshhg:18608' && expected === 'CA')) assert.equal(result.island.source, 'statcan-cbf-pr');
  if (id === 'gshhg:87717' || (id === 'gshhg:92768' && expected === 'JP')) assert.equal(result.island.source, 'mlit-n03-national');
  if (expected === 'JP' && !id) assert.equal(result.island.status, 'japan-position');
}
// Independent GSHHG + FieldMaps interior anchors on both sides of each shared
// island. The political code belongs to the pin; the physical ID spans the island.
const sharing = [
  { id: 8, pins: [[-4.72564, 138.71403, 'ID'], [-6.63990, 144.36179, 'PG']] },
  { id: 9, pins: [[4.53794, 114.46844, 'BN'], [0.10491, 113.32523, 'ID'], [3.93732, 114.61303, 'MY']] },
  { id: 26, pins: [[54.64134, -6.88882, 'GB'], [53.41606, -7.95824, 'IE']] },
  { id: 29, pins: [[18.77655, -70.12528, 'DO'], [18.98205, -72.28342, 'HT']] },
  { id: 35, pins: [[-53.84180, -68.09469, 'AR'], [-53.69923, -69.32612, 'CL']] },
  { id: 51, pins: [[-9.69354, 124.29676, 'ID'], [-8.88108, 125.76398, 'TL']] },
  { id: 564, pins: [[4.08436, 117.85811, 'ID'], [4.20940, 117.73188, 'MY']] },
  { id: 1592, pins: [[18.07673, -63.05870, 'MF'], [18.03950, -63.06954, 'SX']] },
] as const;
for (const { id, pins } of sharing) {
  for (const [lat, lon, owner] of pins) {
    const result = lookup(lat, lon);
    assert.deepEqual(result.island.countryCodes, [owner]);
    assert.equal(result.physicalIslandId, `gshhg:${id}`);
    assert.equal(result.territorialTopology.landform, 'island');
    assert.deepEqual(result.territorialTopology.sharedIslandCountryCodes, pins.map(pin => pin[2]));
    assert.equal(result.territorialTopology.physicalSource.source, 'gshhg-full');
  }
}

const territories = [
  [45.968, 8.972, 'IT', 'enclave', 'mainland'],      // Campione d'Italia
  [42.465, 1.980, 'ES', 'enclave', 'mainland'],      // Llívia
  [47.7, 8.68333, 'DE', 'enclave', 'mainland'],      // Büsingen
  [-29.31, 27.49, 'LS', 'enclaved-state', 'mainland'],
  [-12.065, 34.731, 'MW', 'enclave', 'island'],     // Likoma in Lake Malawi
  [-12.019722222, 34.623611111, 'MW', 'enclave', 'island'], // Chizumulu in Lake Malawi
  [4.56, 115.13, 'BN', 'coastal-exclave', 'island'],       // Temburong on Borneo
  [-9.24, 124.36, 'TL', 'coastal-exclave', 'island'],      // Oecusse on Timor
] as const;
for (const [lat, lon, code, kind, landform] of territories) {
  const result = lookup(lat, lon);
  assert.equal(result.territorialTopology?.landform, landform);
  assert.equal(result.territorialTopology?.administration?.code, code);
  assert.equal(result.territorialTopology?.administration?.kind, kind);
  if (landform === 'mainland') {
    assert.equal(result.island, null);
    assert.equal(result.physicalIslandId, undefined);
  } else {
    assert.deepEqual(result.island.countryCodes, [code]);
  }
}
// These physically distinct islands overlap parts of a more generalized
// coastal exclave polygon. They must not inherit that mainland-only feature.
const offshore = [
  [60.610903, -164.80564600617583, 'gshhg:194'],
  [56.645875, -132.398389, 'gshhg:1751'],
  [55.1982915, 21.255011230468753, 'gshhg:70052'],
] as const;
for (const [lat, lon, id] of offshore) {
  const result = lookup(lat, lon);
  assert.equal(result.physicalIslandId, id);
  assert.equal(result.territorialTopology?.landform, 'island');
  assert.equal(result.territorialTopology?.administration, undefined);
}
// Administrative disjunction alone previously certified all five as shoreline
// islands. The independent GSHHG continental outline intersects each feature.
const conflictingShorelines = [
  [36.376087, -121.90695459408391],     // FieldMaps component 331955, US
  [42.57064305, -9.046625339587528],    // 144920, ES
  [44.6566645, -1.0360120694519146],    // 163116, FR
  [64.77253725, 11.636445418809949],    // 240901, NO
  [45.2803895, 12.165092762919219],     // 205011, IT
] as const;
for (const [lat, lon] of conflictingShorelines) {
  const result = lookup(lat, lon);
  assert.equal(result.physicalIslandId, undefined);
  assert.equal(result.island, null);
}
assert.equal(lookup(45.78, -81.97).territorialTopology, null); // Lake Manitou water
const mayotte = lookup(-12.78, 45.18);
assert.equal(mayotte.island.status, 'disputed');
assert.deepEqual(mayotte.island.claimantCodes, ['FR', 'KM']);
assert.deepEqual(mayotte.island.countryCodes, []);
assert.equal(mayotte.deliveryRegion, null);

// The raw global pack can cover ponds with a surrounding island or miss a small
// island inside a lake. Check the public result against the regional shorelines.
const reviewedShorelines = [
  // Oceania controls include a lake in an island and both encodings of the date line.
  [-16.805, 180, 'island', 'FJ', 'Taveuni'],
  [-16.805, -180, 'island', 'FJ', 'Taveuni'],
  [-16.7905, 180, 'water'], // The former coarse Fiji land record reaches the strait.
  [-17.74805, 168.29543, 'island', 'VU', 'Ifira'],
  [-14.264, 167.521, 'water'], // Lake Letas
  [-31.99631, 115.518484, 'water'], // Salt lake on Wadjemup
  [-44.346133, -176.176697, 'island', 'NZ', 'Rangatira (South East Island)'],
  [7.124162, 171.350434, 'island', 'MH', 'Ejit'],
  [7.125775, 171.346069, 'unknown'], // Majuro reef flat
  [5.330939, 163.029175, 'island', 'FM', 'Lelu'],
  [7.160866, 134.376131, 'water'], // Eil Malk's enclosed marine lake
  [-0.53525, 166.922625, 'water'], // Buada Lagoon
  [-13.910377, -171.8279551, 'water'], // Lake Lanotoʻo
  [-13.3031254, -176.236127, 'island', 'WF', 'Uvea', 'FR'],
  [-8.62834, 179.10186, 'island', 'TV', 'Funafala'],
  [1.983625, -157.476375, 'island', 'KI', 'Kiritimati'],
  [-18.9376, -159.7346, 'island', 'CK', 'Tapuaetai (One Foot Island)'],
  [-16.78895, 180, 'water'], // Open water at the old north edge of the survey
  [-8.6282, 179.0975, 'unknown'], // Funafala reef flat
  [-18.9299846, -159.7296667, 'island', 'CK', 'Tekopua'],
  [48.0098831, -88.7709104, 'island', 'US', 'Ryan Island'],
  [48.006, -88.768, 'water'],
  [41.82519335, -82.635375, 'island', 'CA', 'Pelee Island'],
  [41.8251845, -82.6387186, 'unknown'],
  [24.48328, -110.40348, 'island', 'MX', 'Isla Ballena'],
  [21.22866, -86.72972, 'water'], // Salina Grande on Isla Mujeres
  [31.77, -116.624, 'mainland'],
  [37.8267, -122.423, 'island', 'US', 'Alcatraz Island'],
  [36.809938, -121.784722, 'unknown'], // State Route 1 bridge deck
  [37.8295, -75.987279, 'water'], // Mailboat Harbor
  [18.318471, -65.232749, 'island', 'PR', 'Culebrita', 'US'],
  [18.320461, -65.236151, 'water'], // Laguna de Molino
  [18.307698, -64.703533, 'water'], // Salt Pond, St. John
  [16.1700962, -61.1159541, 'island', 'GP', 'Terre de Bas', 'FR'],
  [16.1716198, -61.1193224, 'water'], // Terre de Bas western saline
  [17.724379, -64.656069, 'unknown'], // Great Pond seasonal marsh
] as const;
for (const [lat, lon, landform, code, name, sovereign = code] of reviewedShorelines) {
  const result = lookup(lat, lon);
  const place = `${lat},${lon}`;
  assert.equal(result.deliveryRegion, null, place);
  assert.equal(result.physicalIslandId, undefined, place);
  if (landform === 'island') {
    assert.deepEqual(result.island?.countryCodes, [code], place);
    assert.deepEqual(result.island?.sovereignCodes, [sovereign], place);
    assert.equal(result.island?.territory, name, place);
  } else {
    assert.equal(result.island, null, place);
  }
  assert.equal(result.territorialTopology?.landform, landform === 'water' ? undefined : landform, place);
}
const count = controls.length + reviewedShorelines.length + sharing.reduce((n, group) => n + group.pins.length, 0) + territories.length + offshore.length + conflictingShorelines.length + 2;
console.log(`Matched all ${count} complete-pack controls.`);
