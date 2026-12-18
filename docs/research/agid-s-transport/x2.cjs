// Size experiment only. Fixed fields are defined solely for these local fixtures.
// Never used to issue or accept a live AGID-S token.
const { createCipheriv, createDecipheriv, randomBytes } = require('node:crypto');
const { AGID_BASE32_ALPHABET: digits } = require('../../../src/lib/agidContract.ts');
const purposes = ['delivery', 'humanitarian', 'evacuation', 'domestic-violence',
  'refugee-support', 'pos', 'support', 'general'];
const precisions = ['coarse', 'standard'];

function requireValid(value) {
  if (!value) throw new Error('invalid fixture');
}

function integer(value) {
  requireValid(Number.isSafeInteger(value) && value > 0);
  const bytes = Buffer.alloc(8);
  bytes.writeBigUInt64BE(BigInt(value));
  return bytes;
}

// The V1 issuer encodes a random 16-byte jti as 26 unpadded base32 symbols.
function jtiBytes(text) {
  requireValid(text.length === 26);
  let bits = 0n;
  for (const c of text) {
    const n = digits.indexOf(c);
    requireValid(n >= 0);
    bits = (bits << 5n) | BigInt(n);
  }
  requireValid((bits & 3n) === 0n);
  return Buffer.from((bits >> 2n).toString(16).padStart(32, '0'), 'hex');
}

function jtiText(bytes) {
  let bits = BigInt('0x' + bytes.toString('hex')) << 2n;
  let text = '';
  for (let i = 0; i < 26; i++) {
    text = digits[Number(bits & 31n)] + text;
    bits >>= 5n;
  }
  return text;
}

function buildFixture(payload, kid, createdMs) {
  const p = purposes.indexOf(payload.purpose);
  const q = precisions.indexOf(payload.precision);
  requireValid(p >= 0 && q >= 0 && /^[K]{1,48}$/.test(kid) && payload.agid.length === 12);
  const header = Buffer.concat([Buffer.from('AGX2'), integer(createdMs),
    Buffer.from([kid.length]), Buffer.from(kid, 'ascii')]);
  const plain = Buffer.concat([Buffer.from(payload.agid, 'ascii'),
    integer(payload.iat), integer(payload.exp), Buffer.from([p, q]), jtiBytes(payload.jti)]);
  requireValid(plain.length === 46);
  // Independent key per sample. The authenticated header includes the format and timestamp.
  const key = randomBytes(32);
  const nonce = randomBytes(12);
  const cipher = createCipheriv('aes-256-gcm', key, nonce, { authTagLength: 16 });
  cipher.setAAD(header);
  const data = Buffer.concat([header, nonce, cipher.update(plain), cipher.final(), cipher.getAuthTag()]);
  return { key, data };
}

function readFixture(data, key) {
  const k = data[12];
  requireValid(data.subarray(0, 4).toString('hex') === '41475832'
    && k > 0 && k <= 48 && data.length === 87 + k);
  const headerEnd = 13 + k;
  const nonceEnd = headerEnd + 12;
  const auth = createDecipheriv('aes-256-gcm', key, data.subarray(headerEnd, nonceEnd),
    { authTagLength: 16 });
  auth.setAAD(data.subarray(0, headerEnd));
  auth.setAuthTag(data.subarray(-16));
  const body = Buffer.concat([auth.update(data.subarray(nonceEnd, -16)), auth.final()]);
  return {
    createdMs: Number(data.readBigUInt64BE(4)),
    kid: data.subarray(13, headerEnd).toString('ascii'),
    payload: {
      agid: body.subarray(0, 12).toString('ascii'),
      iat: Number(body.readBigUInt64BE(12)), exp: Number(body.readBigUInt64BE(20)),
      purpose: purposes[body[28]], precision: precisions[body[29]],
      jti: jtiText(body.subarray(30)),
    },
  };
}

module.exports = { buildFixture, readFixture, purposes };
