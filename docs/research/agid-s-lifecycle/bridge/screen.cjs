// Research-only local interface. The holder submits only the token.
// The fixture supplies an authenticated principal, clock, registry and separate key store.
const { createAgidSecureToken, generateAgidSecureKey, openAgidSecureToken } =
  require('../../../../src/lib/agidSecureShare.ts');

const scope = ['issuer', 'job', 'actor', 'revision', 'assignment', 'permit'];
const valid = t => Number.isSafeInteger(t) && t >= 0;
const deny = () => ({ status: 'DENY' });

async function issueFixture(binding, nowMs, ttlSeconds, purpose = 'delivery', keys = {}) {
  const key = keys.key ?? generateAgidSecureKey();
  const kid = keys.kid ?? 'lab-0001';
  const exp = Math.floor(nowMs / 1000) + ttlSeconds;
  const token = await createAgidSecureToken({
    agid: 'ZZ' + '0'.repeat(10), purpose, precision: 'standard',
    key, keyId: kid, now: nowMs, exp,
  });
  const opened = await openAgidSecureToken({ key, token, expectedKeyId: kid, now: nowMs });
  if (!opened.ok) throw new Error('invalid synthetic fixture');
  // This binding is created on issuance, never inferred from a presented token.
  return { token, key, record: { ...binding, kid, jti: opened.payload.jti } };
}

async function screen(token, key, record, state) {
  if (!record || !state || state.authenticated !== true ||
      state.purpose !== 'delivery' || !valid(state.nowMs)) return deny();
  if (state.current !== true) return { status: 'HOLD' };
  if (state.active !== true || !valid(state.grantEndMs) ||
      typeof record.kid !== 'string' || !record.kid ||
      scope.some(k => typeof record[k] !== 'string' || !record[k] || record[k] !== state[k]))
    return deny();
  let opened;
  try {
    opened = await openAgidSecureToken({ token, key, now: state.nowMs,
      expectedKeyId: record.kid, expectedPurpose: 'delivery' });
  } catch {
    return deny();
  }
  if (!opened.ok || opened.payload.jti !== record.jti) return deny();
  const start = opened.payload.iat * 1000;
  const end = opened.payload.exp * 1000;
  if (!valid(start) || !valid(end) || start > state.nowMs) return deny();
  const endMs = Math.min(end, state.grantEndMs);
  if (state.nowMs >= endMs) return deny();
  // CONTINUE permits further policy checks only. No consumption or delivery here.
  return { status: 'CONTINUE', endMs };
}

module.exports = { issueFixture, screen };
