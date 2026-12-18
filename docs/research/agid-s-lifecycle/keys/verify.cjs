// Local fixtures only. The ledger stands in for a trusted, current issuer view.
const fs = require('node:fs');
const path = require('node:path');
const { randomBytes } = require('node:crypto');
const { createAgidSecureToken, generateAgidSecureKey, openAgidSecureToken } =
  require('../../../../src/lib/agidSecureShare.ts');

const origin = Date.UTC(2026, 11, 19);
const cutover = 60_000;
const withdrawal = 75_000;
const lifetime = 240_000;
const location = 'ZZ' + '0'.repeat(10); // synthetic format fixture, no location lookup

function check(condition) {
  if (!condition) throw new Error('fixture mismatch');
}

function canIssue(recipient, epoch, t) {
  return t >= 0 && epoch === Number(t >= cutover) && (recipient !== 0 || t < withdrawal);
}

function open(grant, key, t, purpose = 'delivery') {
  return openAgidSecureToken({
    token: grant.token, key, expectedKeyId: grant.kid,
    expectedPurpose: purpose, now: origin + t,
  });
}

async function issue(recipient, epoch) {
  const start = epoch * cutover;
  check(canIssue(recipient, epoch, start));
  const key = generateAgidSecureKey();
  const kid = randomBytes(6).toString('base64url');
  const grant = {
    recipient, epoch, key, kid,
    token: await createAgidSecureToken({
      agid: location, key, keyId: kid, now: origin + start,
      exp: (origin + start + lifetime) / 1000,
      purpose: 'delivery', precision: 'standard',
    }),
  };
  const result = await open(grant, key, start);
  check(result.ok && result.payload.agid === location);
  return { ...grant, jti: result.payload.jti };
}

// The caller identity, clock, and grant registration are fixed by the test harness.
// A recipient holding a raw key is not forced to go through this gate.
async function gate(grant, recipient, t, { grace = 30_000, current = true, purpose = 'delivery' } = {}) {
  if (recipient !== grant.recipient) return 'deny';
  if (!current) return 'hold';
  if (recipient === 0 && t >= withdrawal) return 'deny';
  if (t < grant.epoch * cutover || (grant.epoch === 0 && t >= cutover + grace)) return 'deny';
  const result = await open(grant, grant.key, t, purpose);
  return result.ok && result.payload.jti === grant.jti ? 'allow' : 'deny';
}

async function boundaries([removed, active]) {
  const [before, after] = active;
  const cases = [
    [before, 1, -1, 'deny'], [before, 1, 0, 'allow'],
    [before, 1, 59999, 'allow'], [before, 1, 60000, 'allow'],
    [before, 1, 89999, 'allow'], [before, 1, 90000, 'deny'],
    [after, 1, 59999, 'deny'], [after, 1, 60000, 'allow'],
    [after, 1, 90000, 'allow'], [after, 1, 299999, 'allow'],
    [after, 1, 300000, 'deny'], [after, 1, 60000, 'hold', { current: false }],
    [after, 1, 60000, 'deny', { purpose: 'general' }],
    [after, 0, 60000, 'deny'], [removed[1], 1, 60000, 'deny'],
    [removed[0], 0, 74999, 'allow'], [removed[0], 0, 75000, 'deny'],
    [removed[1], 0, 74999, 'allow'], [removed[1], 0, 75000, 'deny'],
    [after, 1, 75000, 'allow'],
  ];
  const gates = { allow: 0, deny: 0, hold: 0 };
  for (const [grant, recipient, t, expected, options] of cases) {
    const observed = await gate(grant, recipient, t, options);
    check(observed === expected);
    gates[observed]++;
  }
  const issuance = [
    [1, 0, 59999, true], [1, 0, 60000, false],
    [1, 1, 59999, false], [1, 1, 60000, true],
    [0, 1, 74999, true], [0, 1, 75000, false], [1, 1, 75000, true],
  ];
  for (const [recipient, epoch, t, expected] of issuance) {
    check(canIssue(recipient, epoch, t) === expected);
  }
  const windows = [];
  for (const grace of [0, 30_000, 240_000]) {
    const stop = Math.min(cutover + grace, lifetime);
    check(await gate(before, 1, stop - 1, { grace }) === 'allow');
    check(await gate(before, 1, stop, { grace }) === 'deny');
    windows.push({ graceMs: grace, oldGrantWindowAfterCutoverMs: stop - cutover });
  }
  // Explicit controls: registry withdrawal and key retirement are not retroactive erasure.
  const cached = [[before, 90_000], [removed[0], 75_000], [removed[1], 75_000]];
  for (const [grant, t] of cached) {
    check(await gate(grant, grant.recipient, t) === 'deny');
    check((await open(grant, grant.key, t)).ok);
  }
  return { gates, issuanceChecks: issuance.length, windows, cachedKeyStillOpens: cached.length };
}

async function verify() {
  const rows = [];
  let policy;
  for (const recipients of [1, 2, 4, 8, 16, 32]) {
    const pairs = [];
    for (let i = 0; i < recipients; i++) pairs.push([await issue(i, 0), await issue(i, 1)]);
    if (recipients === 2) policy = await boundaries(pairs);
    const grants = pairs.flat();
    for (const prop of ['kid', 'jti']) {
      check(new Set(grants.map(g => g[prop])).size === grants.length);
    }
    const row = { recipients, bytesPerEpoch: 0, own: 0, sameEpochOther: 0, oldToNew: 0, newToOld: 0 };
    for (const target of grants) {
      const size = Buffer.byteLength(target.token);
      check(size === 527);
      if (target.epoch === 1) row.bytesPerEpoch += size;
      for (const source of grants) {
        // Hold the expected key label fixed to the target so mismatches test the actual key.
        const result = await open(target, source.key, cutover);
        if (source === target) {
          check(result.ok && result.payload.jti === target.jti);
          row.own++;
        } else {
          check(!result.ok && result.error === 'decrypt-failed');
          if (source.epoch === target.epoch) row.sameEpochOther++;
          else if (source.epoch === 0) row.oldToNew++;
          else row.newToOld++;
        }
      }
    }
    check(row.own === 2 * recipients && row.sameEpochOther === 2 * recipients * (recipients - 1));
    check(row.oldToNew === recipients ** 2 && row.newToOld === recipients ** 2);
    rows.push(row);
  }
  const summary = JSON.stringify({ rows, policy }, null, 2) + '\n';
  const filename = path.join(__dirname, 'results.json');
  if (process.argv[2] === '--write') fs.writeFileSync(filename, summary);
  else check(fs.readFileSync(filename, 'utf8') === summary);
  console.log('PASS: AGID-S key matrix and rotation controls');
}

verify().catch(() => {
  console.error('Verification failed. Check dependencies, fixture rules and aggregate results.');
  process.exitCode = 1;
});
