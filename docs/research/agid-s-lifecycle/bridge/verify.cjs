const fs = require('node:fs');
const path = require('node:path');
const { isDeepStrictEqual } = require('node:util');
const { issueFixture, screen } = require('./screen.cjs');
const t = Date.UTC(2026, 11, 19);
const binding = { issuer: 'issuer-a', actor: 'courier-a', job: 'job-a', revision: 'r-a',
  assignment: 'shift-a', permit: 'permit-a' };
const live = { ...binding, purpose: 'delivery', current: true,
  authenticated: true, active: true, nowMs: t, grantEndMs: t + 1000 };

async function run() {
  const f = await issueFixture(binding, t, 1);
  const report = { statuses: { CONTINUE: 0, HOLD: 0, DENY: 0 }, boundaries: 0, controls: 0 };
  async function test(delta, status, endMs, data = f) {
    const result = await screen(data.token, data.key, data.record, { ...live, ...delta });
    const expected = status === 'CONTINUE' ? { status, endMs } : { status };
    if (!isDeepStrictEqual(result, expected)) throw new Error('unexpected decision');
    report.statuses[status]++;
  }

  // Compare against an explicit table of cutoffs in milliseconds.
  for (const [limit, cutoff] of [[750, 750], [1000, 1000], [1250, 1000]]) {
    for (const elapsed of [-1, 0, 749, 750, 751, 999, 1000, 1001, 1249, 1250]) {
      const expected = elapsed >= 0 && elapsed < cutoff ? 'CONTINUE' : 'DENY';
      await test({ nowMs: t + elapsed, grantEndMs: t + limit }, expected, t + cutoff);
      report.boundaries++;
    }
  }
  for (const change of [
    { issuer: 'other' }, { job: 'other' }, { actor: 'other' }, { revision: 'other' },
    { assignment: 'other' }, { permit: 'other' }, { authenticated: false, current: false },
    { purpose: 'general' }, { active: false }, { nowMs: 1.5 }, { grantEndMs: '1000' },
  ]) await test(change, 'DENY');
  await test({ current: false }, 'HOLD');
  await test({}, 'CONTINUE', t + 1000);
  const reissued = await issueFixture(binding, t, 1, 'delivery', f);
  const otherPurpose = await issueFixture(binding, t, 1, 'general', f);
  for (const data of [
    { ...f, token: reissued.token }, otherPurpose,
    { ...f, key: (await issueFixture(binding, t, 1)).key },
    { ...f, record: { ...f.record, kid: 'another' } },
  ]) await test({}, 'DENY', null, data);

  report.controls = Object.values(report.statuses).reduce((a, b) => a + b) - report.boundaries;
  const file = path.join(__dirname, 'results.json');
  const json = JSON.stringify(report, null, 2) + '\n';
  if (process.argv[2] === '--write') fs.writeFileSync(file, json);
  if (fs.readFileSync(file, 'utf8') !== json) throw new Error('results');
  console.log('PASS local preflight', report.statuses);
}

run().catch(() => { console.error('Preflight experiment failed.'); process.exitCode = 1; });
