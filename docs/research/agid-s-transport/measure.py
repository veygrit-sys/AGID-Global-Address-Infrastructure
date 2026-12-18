"""Private pipe between the local token generator and the media round trips."""
import base64
import json
import sys
from collections import Counter
from urllib.parse import quote

import ndef
import numpy as np
import segno
import zxingcpp

ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
STANDARD = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
LIMITS = (144, 496, 872)
MODES = ('posText', 'compactText', 'compactBinary', 'fixtureMime', 'fixtureOpaque')
LEVELS = ('M', 'Q', 'H')


def check(ok, label):
    if not ok:
        raise ValueError(label)


def b32(data):
    return base64.b32encode(data).decode().rstrip('=').translate(str.maketrans(STANDARD, ALPHABET))


def raw(text):
    standard = text.translate(str.maketrans(ALPHABET, STANDARD))
    data = base64.b32decode(standard + '=' * (-len(standard) % 8))
    check(b32(data) == text, 'noncanonical base32')
    return data


def b(n):
    return (8 * n + 4) // 5


def encode_json(obj):
    return json.dumps(obj, separators=(',', ':')).encode('ascii')


def pack(token):
    check(token.startswith('AGIDS1-'), 'prefix')
    obj = json.loads(raw(token[7:]))
    check(list(obj) == ['v', 'alg', 'kid', 'n', 'c', 't']
          and obj['v'] == 1 and obj['alg'] == 'A256GCM', 'layout')
    kid = obj['kid'].encode('ascii')
    nonce, cipher, tag = (raw(obj[x]) for x in ('n', 'c', 't'))
    check(1 <= len(kid) <= 48 and len(nonce) == 12 and cipher and len(tag) == 16, 'width')
    return bytes([len(kid)]) + kid + nonce + cipher + tag, len(cipher)


def expand(buf):
    check(buf and 1 <= buf[0] <= 48 and len(buf) > buf[0] + 29, 'packed length')
    off = 1 + buf[0]
    obj = dict(v=1, alg='A256GCM', kid=buf[1:off].decode('ascii'),
               n=b32(buf[off:off+12]), c=b32(buf[off+12:-16]), t=b32(buf[-16:]))
    return 'AGIDS1-' + b32(encode_json(obj))


def wrapper(text, created):
    obj = dict(version=1, profile='agid-pos-acceptance-v1', transport='ndef-text',
               createdAt=created, payload=text)
    return 'agid:nfc:' + quote(encode_json(obj), safe="~()*!.'-_")


def qr(text, level, mask):
    code = segno.make_qr(text, mode='alphanumeric', error=level, boost_error=False, mask=mask)
    matrix = np.asarray([list(row) for row in code.matrix], dtype=np.uint8)
    check(matrix.shape == (17 + 4 * code.version,) * 2, 'qr dimension')
    pixels = (255 - np.pad(matrix, 4) * 255).repeat(4, axis=0).repeat(4, axis=1)
    scan = zxingcpp.read_barcode(pixels, formats=zxingcpp.BarcodeFormat.QRCode)
    check(scan is not None and scan.bytes == text.encode('ascii'), 'qr read')
    return code.version


def ndef_test(value, record_type='application/octet-stream'):
    is_text = isinstance(value, str)
    record = (ndef.TextRecord(value, 'en') if is_text
              else ndef.Record(record_type, '', value))
    payload = b''.join(ndef.message_encoder([record]))
    size = len(payload)
    length = bytes([size]) if size < 255 else b'\xff' + size.to_bytes(2, 'big')
    block = b'\x03' + length + payload + b'\xfe'
    start = 4 if block[1] == 255 else 2
    decoded_size = int.from_bytes(block[2:4], 'big') if start == 4 else block[1]
    check(decoded_size == len(block) - start - 1, 'tlv size')
    decoded, = ndef.message_decoder(block[start:-1])
    check(decoded.type == record.type, 'record type')
    recovered = decoded.text if is_text else bytes(decoded.data)
    check(value == recovered, 'ndef round trip')
    return len(block), recovered


def measure(row, i):
    token, k, created = row['token'], row['k'], row['createdAt']
    packed, p = pack(token)
    check(packed[0] == k and len(packed) == 29 + k + p, 'packed size')
    compact = 'AGX1-' + b32(packed)
    check(len(token) == 7 + b(99 + k + b(p)), 'current size')
    check(len(compact) == 5 + b(29 + k + p), 'compact size')
    check(expand(raw(compact[5:])) == token, 'text reconstruction')

    # Each pair uses the same mask. All eight masks are represented for each purpose.
    versions = {level: [qr(t, level, i % 8) for t in (token, compact)] for level in LEVELS}
    original = wrapper(token, created)
    check(row['pos'] == original and len(original) == 195 + len(token), 'wrapper agreement')
    n1, _ = ndef_test(original)
    n2, _ = ndef_test(wrapper(compact, created))
    check(n1 == 210 + len(token) and n2 == 210 + len(compact), 'text NDEF total')
    check(len(created) == 24, 'timestamp')
    n3, recovered = ndef_test(b'AGX1' + created.encode('ascii') + packed)
    mime_size = 57 + k + p + 27  # all payloads in this run are <256 bytes
    check(n3 == mime_size + (3 if mime_size < 255 else 5), 'MIME total')
    check(recovered[:4] == b'AGX1', 'binary prefix')
    restored = expand(recovered[28:])
    check(wrapper(restored, recovered[4:28].decode('ascii')) == original, 'POS reconstruction')
    fixed = base64.b64decode(row['packedFixture'], validate=True)
    n4, mime_copy = ndef_test(fixed)
    n5, opaque_copy = ndef_test(fixed, 'unknown')
    check(len(fixed) == 87 + k and n4 == 117 + k and n5 == 93 + k, 'fixed width')
    check(mime_copy == opaque_copy == fixed, 'fixed copy')
    result = dict(cipherBytes=p, qrChars=[len(token), len(compact)], qrVersions=versions,
                  nfcBytes=[n1, n2, n3, n4, n5])
    return result, restored, base64.b64encode(opaque_copy).decode()


def main():
    rows = json.load(sys.stdin)
    count = len(rows)
    check(count == 384, 'row count')
    report = dict(cases=count, qrDecoded=0, ndefDecoded=0, nfcOrder=MODES,
                  qrOrder=['original', 'compact'], capacityBytes=LIMITS)
    groups, restored, fixtures = {}, [], []
    grid = [['purpose', 'precision', 'kidBytes', 'cipherBytes', 'v1Chars', 'x1Chars',
             'v1M', 'x1M', 'v1Q', 'x1Q', 'v1H', 'x1H', *MODES]]
    fits, ranges, versions = Counter(), [], {level: [] for level in LEVELS}
    for i, row in enumerate(rows):
        out, token, fixture = measure(row, i)
        fixtures.append(fixture)
        restored.append(token)
        report['qrDecoded'] += len(LEVELS) * 2
        report['ndefDecoded'] += len(MODES)
        purpose, k = row['purpose'], row['k']
        grid.append([purpose, row['precision'], k, out['cipherBytes'], *out['qrChars'],
                     *(v for level in LEVELS for v in out['qrVersions'][level]), *out['nfcBytes']])
        group = groups.setdefault(purpose, dict(precision=row['precision'],
                                                 fittedKeys496=[], samples={}))
        check(k == 1 + i % 48, 'order')
        if k in (1, 8, 48):
            group['samples'][str(k)] = out
        if out['nfcBytes'][1] <= 496:
            group['fittedKeys496'].append(k)
        for mode, total in zip(MODES, out['nfcBytes']):
            for cap in LIMITS:
                fits[mode, cap] += int(total <= cap)
        ranges.append(out['qrChars'] + out['nfcBytes'])
        for level in LEVELS:
            versions[level].append(out['qrVersions'][level])
    check(len(groups) == 8, 'purpose count')
    for group in groups.values():
        keys = group.pop('fittedKeys496')
        check(keys == list(range(1, len(keys) + 1)), 'threshold')
        group['maxKidAt496CompactText'] = len(keys)
    report['fits'] = {mode: [fits[mode, cap] for cap in LIMITS] for mode in MODES}
    report['ranges'] = [[min(col), max(col)] for col in zip(*ranges)]
    report['qrVersions'] = {level: [[min(col), max(col)] for col in zip(*pairs)]
                            for level, pairs in versions.items()}
    report['purposes'] = groups
    print(json.dumps(dict(restored=restored, fixtures=fixtures, report=report, grid=grid)))


if __name__ == '__main__':
    try:
        if sys.stdout.isatty():
            raise ValueError('use verify.cjs')
        main()
    except Exception:
        sys.exit('Media check failed. No payload logged.')
