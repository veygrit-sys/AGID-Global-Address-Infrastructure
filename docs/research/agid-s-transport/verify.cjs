// Offline experiment. Only measurements persist. Synthetic tokens pass through a local child process pipe.
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const { isDeepStrictEqual } = require('node:util');
const { buildFixture, readFixture, purposes } = require('./x2.cjs');
const path = require('node:path');
const {
  createAgidSecureToken, generateAgidSecureKey, openAgidSecureToken,
} = require('../../../src/lib/agidSecureShare.ts');

const now = Date.UTC(2026, 11, 19);
const exp = now / 1000 + 240;
const highRisk = new Set(purposes.slice(1, 5));
const agid = 'ZZ' + '0'.repeat(10); // synthetic, never resolved
const createdAt = new Date(now).toISOString();

function check(value, label) {
  if (!value) throw new Error(label);
}

// Model the POS text wrapper, fixed timestamp, no optional device/tag identifiers.
function posText(payload) {
  return 'agid:nfc:' + encodeURIComponent(JSON.stringify({
    version: 1, profile: 'agid-pos-acceptance-v1', transport: 'ndef-text', createdAt, payload,
  }));
}

async function run() {
  const inputs = [];
  const privateKeys = [];
  const controls = [];
  for (const purpose of purposes) {
    const precision = highRisk.has(purpose) ? 'coarse' : 'standard';
    for (let k = 1; k <= 48; k++) {
      const key = generateAgidSecureKey();
      const keyId = 'K'.repeat(k);
      const token = await createAgidSecureToken({ agid, key, keyId, now, exp, purpose, precision });
      const original = await openAgidSecureToken({ token, key, now,
        expectedKeyId: keyId, expectedPurpose: purpose });
      check(original.ok, 'source fixture');
      const { key: localKey, data } = buildFixture(original.payload, keyId, now);
      controls.push({ localKey, expected: { createdMs: now, kid: keyId, payload: original.payload } });
      inputs.push({ purpose, precision, k, token, pos: posText(token), createdAt,
        packedFixture: data.toString('base64') });
      privateKeys.push(key);
    }
  }

  // No command-line arguments or temporary files containing tokens.
  const child = spawnSync(process.env.PYTHON || 'python3', ['-B', 'measure.py'], {
    cwd: __dirname, encoding: 'utf8', input: JSON.stringify(inputs), maxBuffer: 4 * 1024 * 1024,
  });
  check(child.status === 0, 'media checks failed');
  const { restored, fixtures, report, grid } = JSON.parse(child.stdout);
  check(fixtures.length === inputs.length && restored.length === inputs.length && report.cases === inputs.length, 'case count');
  for (const [i, token] of restored.entries()) {
    const { purpose, precision, k } = inputs[i];
    check(token === inputs[i].token, 'token round trip');
    const data = Buffer.from(fixtures[i], 'base64');
    const { localKey, expected } = controls[i];
    check(isDeepStrictEqual(readFixture(data, localKey), expected), 'field round trip');
    // Local negative controls only. Header, ciphertext, and authentication tag.
    for (const offset of [5, data.length - 17, data.length - 1]) {
      const changed = Buffer.from(data);
      changed[offset] ^= 1;
      let rejected = false;
      try { readFixture(changed, localKey); } catch { rejected = true; }
      check(rejected, 'authentication control');
    }
    const shared = { key: privateKeys[i], token, expectedKeyId: 'K'.repeat(k), expectedPurpose: purpose };
    const valid = await openAgidSecureToken({ ...shared, now: exp * 1000 - 1 });
    check(valid.ok && valid.payload.agid === agid && valid.payload.precision === precision
      && valid.payload.iat === now / 1000 && valid.payload.exp === exp, 'validity boundary');
    const expired = await openAgidSecureToken({ ...shared, now: exp * 1000 });
    check(!expired.ok && expired.error === 'expired', 'expired');
    const mismatched = await openAgidSecureToken({ ...shared, now,
      expectedPurpose: purpose === 'delivery' ? 'general' : 'delivery' });
    check(!mismatched.ok && mismatched.error === 'purpose-mismatch', 'purpose');
  }
  report.validBeforeExpiry = inputs.length;
  report.expiredAtBoundary = inputs.length;
  report.wrongPurposeRejected = inputs.length;
  report.fixtureFieldMatches = inputs.length;
  report.fixtureNegativeControls = 3 * inputs.length;
  check(grid.length === 385 && grid.every(row => row.length === 17), 'case count');
  const csv = grid.map(row => row.join(',')).join('\n') + '\n';
  const json = JSON.stringify(report, null, 2) + '\n';
  for (const [filename, text] of [['results.json', json], ['measurements.csv', csv]]) {
    check(!text.includes(agid) && !text.includes('AGIDS1-') && !text.includes('AGX1-'), 'output privacy');
    const file = path.join(__dirname, filename);
    if (process.argv[2] === '--write') fs.writeFileSync(file, text);
    else check(text === fs.readFileSync(file, 'utf8'), 'measurement mismatch');
  }
  if (process.argv[2] !== '--write') {
    const html = fs.readFileSync(path.join(__dirname, 'comparison.html'), 'utf8');
    check(html.includes(csv.trimEnd()), 'measurement mismatch');
  }
  console.log('PASS', { cases: report.cases, qr: report.qrDecoded,
    ndef: report.ndefDecoded, verifiedPerPolicy: inputs.length });
}

run().catch(error => {
  // Never log a parser exception, a key, a child process buffer or a payload.
  const safe = ['source fixture', 'field round trip', 'authentication control', 'case count', 'token round trip', 'validity boundary', 'expired', 'purpose',
    'media checks failed', 'measurement mismatch', 'output privacy'];
  console.error(safe.includes(error.message) ? error.message : 'check runtime, dependencies and input');
  process.exitCode = 1;
});
