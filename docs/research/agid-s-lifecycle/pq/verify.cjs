// Synthetic provisioning experiment. This is neither a network protocol nor a key store.
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { createAgidSecureToken, openAgidSecureToken } =
  require('../../../../src/lib/agidSecureShare.ts');

const profiles = [
  ['x25519', 'ed25519'],
  ['ml-kem-512', 'ml-dsa-44'],
  ['ml-kem-768', 'ml-dsa-65'],
  ['ml-kem-1024', 'ml-dsa-87'],
];
const runs = 16;
const now = Date.UTC(2026, 11, 19);
const domain = Buffer.from('agid-s-lab/provision/v1\0');
const spki = key => key.export({ type: 'spki', format: 'der' });
const hash = data => crypto.createHash('sha256').update(data).digest();

function check(value) {
  if (!value) throw new Error('invariant');
}

function context(id, epoch, receiver, issuer, challenge, kid) {
  const numbers = Buffer.alloc(5);
  numbers[0] = id;
  numbers.writeUInt32BE(epoch, 1);
  return Buffer.concat([domain, numbers, hash(spki(receiver)), hash(spki(issuer)),
    challenge, Buffer.from(kid, 'ascii')]);
}

function derive(shared, challenge, transcript) {
  return new Uint8Array(crypto.hkdfSync('sha256', shared, challenge, hash(transcript), 32));
}

// Only the local policy selects a profile, issuer and expected generation.
function receive(message, policy) {
  const { id, epoch, challenge, recipient, issuer, kid } = policy;
  if (!Number.isInteger(id) || !profiles[id] || id !== message.id) return null;
  const [kem, signature] = profiles[id];
  if (recipient.privateKey.asymmetricKeyType !== kem || issuer.asymmetricKeyType !== signature)
    return null;
  const header = context(id, epoch, recipient.publicKey, issuer, challenge, kid);
  if (!message.header.equals(header)) return null;
  const transcript = Buffer.concat([header, message.ciphertext]);
  if (!crypto.verify(null, transcript, issuer, message.signature)) return null;
  return derive(crypto.decapsulate(recipient.privateKey, message.ciphertext), challenge, transcript);
}

async function trial(id, epoch) {
  const [kem, signature] = profiles[id];
  const recipient = crypto.generateKeyPairSync(kem);
  const issuer = crypto.generateKeyPairSync(signature);
  const challenge = crypto.randomBytes(32);
  const kid = crypto.randomBytes(6).toString('base64url');
  const header = context(id, epoch, recipient.publicKey, issuer.publicKey, challenge, kid);
  const { ciphertext, sharedKey } = crypto.encapsulate(recipient.publicKey);
  const transcript = Buffer.concat([header, ciphertext]);
  const message = { id, header, ciphertext, signature: crypto.sign(null, transcript, issuer.privateKey) };
  const policy = { id, epoch, challenge, recipient, issuer: issuer.publicKey, kid };
  const senderKey = derive(sharedKey, challenge, transcript);
  const receiverKey = receive(message, policy);
  check(receiverKey && crypto.timingSafeEqual(senderKey, receiverKey));

  // A correctly signed older profile must also fail when a different profile is required.
  check(receive(message, { ...policy, id: (id + 1) % profiles.length }) === null);
  check(receive({ ...message, id: 255 }, { ...policy, id: 255 }) === null);
  check(receive(message, { ...policy, epoch: epoch + 1 }) === null);
  check(receive(message, { ...policy, challenge: crypto.randomBytes(32) }) === null);
  const changed = Buffer.from(message.signature);
  changed[0] ^= 1;
  check(receive({ ...message, signature: changed }, policy) === null);
  const other = crypto.generateKeyPairSync(kem);
  check(receive(message, { ...policy, recipient: other }) === null);

  const agid = 'ZZ' + '0'.repeat(10);
  const exp = now / 1000 + 240;
  const token = await createAgidSecureToken({ agid, key: senderKey, keyId: kid, now, exp,
    purpose: 'delivery', precision: 'standard' });
  const input = { token, expectedKeyId: kid, key: receiverKey, expectedPurpose: 'delivery' };
  const ok = await openAgidSecureToken({ ...input, now: exp * 1000 - 1 });
  const expired = await openAgidSecureToken({ ...input, now: exp * 1000 });
  const wrong = await openAgidSecureToken({ ...input, now, expectedPurpose: 'general' });
  check(ok.ok && ok.payload.agid === agid && ok.payload.exp === exp);
  check(!expired.ok && expired.error === 'expired');
  check(!wrong.ok && wrong.error === 'purpose-mismatch');
  const measurements = {
    recipientSpki: spki(recipient.publicKey).length, issuerSpki: spki(issuer.publicKey).length,
    header: header.length, kemCiphertext: ciphertext.length, signature: message.signature.length,
    signedBundle: transcript.length + message.signature.length,
    deliveryToken: Buffer.byteLength(token),
  };
  check(measurements.deliveryToken === 527);
  return measurements;
}

async function run() {
  const rows = [];
  for (const [id, [kem, signature]] of profiles.entries()) {
    let sizes;
    for (let epoch = 1; epoch <= runs; epoch++) {
      const sample = await trial(id, epoch);
      if (sizes) check(JSON.stringify(sizes) === JSON.stringify(sample));
      sizes = sample;
    }
    rows.push({ id, kem, signature, runs, bytes: sizes });
  }
  const total = runs * profiles.length;
  const report = { total, profiles: rows, agreedAndOpened: total, expiredRejected: total,
    wrongPurposeRejected: total, provisioningControlsRejected: 6 * total };
  const text = JSON.stringify(report, null, 2) + '\n';
  const file = path.join(__dirname, 'results.json');
  if (process.argv[2] === '--write') fs.writeFileSync(file, text);
  else check(text === fs.readFileSync(file, 'utf8'));
  console.log('PASS provisioning', total, 'round trips and', 6 * total, 'negative controls');
}

run().catch(() => {
  console.error('Provisioning experiment failed. Check Node/OpenSSL support and expected sizes.');
  process.exitCode = 1;
});
