// Run from the repository root after installing its own dependencies:
// node --import tsx scripts/verify-agid-offline.cjs
// Baseline: efa97e9a07715bbb35be4c5f4bbfe72b1b24fb89. No GIS service,
// snapshot, sibling checkout, browser or downloaded geocoder is needed.
'use strict';
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');

// The original 12-character ID is the prefix of its checked form.
// Freeze the independently recorded main-branch cells, not regenerated output.
const pins = [
  [43.0687, 141.3508, 'JP0KXTP57XRZ1PST', 4, 1977812, 262179],
  [35.681236, 139.767125, 'JP05AV8TJGHD1MEQ', 1, 111082, 2056297],
  [57, 3, '7D0GRP5EKET31P3P', 4, 280456, 1003217],
  [0, -180, 'P006000000001DV0', 1, 1048576, 1048576],
  [0, 180, 'P006000000001DV0', 1, 1048576, 1048576],
  [90, 0, 'R00J000000001GSE', 4, 1048576, 1048576],
  [-90, 0, 'AQ0P000000001569', 5, 1048576, 1048576],
];

test('offline AGID issuance, decoding, CLI and bundled WASM agree with the reference cells', async (t) => {
  // Install the guards before importing any application module. Count attempts
  // even if a consumer catches an error and falls back to its local copy.
  let attempts = 0;
  function blocked() {
    attempts += 1;
    throw new Error('Network access attempted during standalone AGID check');
  }
  t.mock.method(globalThis, 'fetch', blocked);
  t.mock.method(require('node:net').Socket.prototype, 'connect', blocked);
  t.mock.method(require('node:dgram').Socket.prototype, 'send', blocked);

  const { encodeAGID, encodeAGID16, decodeAGID } = require('../src/lib/agid.ts');
  const { runAgidCli } = require('../src/lib/agidCli.ts');
  const bytes = readFileSync(join(__dirname, '../public/wasm/agid_core.wasm'));
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const wasm = instance.exports;
  const cell = ({ face, qx, qy }) => ({ face, qx, qy });

  for (const [lat, lon, checked, face, qx, qy] of pins) {
    const expected = { face, qx, qy };
    assert.deepEqual({
      face: wasm.agid_get_quantized_face(lat, lon),
      qx: wasm.agid_get_quantized_qx(lat, lon),
      qy: wasm.agid_get_quantized_qy(lat, lon),
    }, expected);
    const legacy = checked.slice(0, 12);
    assert.deepEqual(decodeAGID(checked), decodeAGID(legacy));
    for (const [id, issue] of [[legacy, encodeAGID], [checked, encodeAGID16]]) {
      const result = issue(lat, lon);
      assert.equal(result.id, id);
      assert.deepEqual(cell(result), expected);
      assert.deepEqual(cell(decodeAGID(id)), expected);
      for (const argv of [
        ['encode', '--lat', String(lat), '--lon', String(lon), '--id-length', String(id.length)],
        ['decode', id],
      ]) {
        const response = await runAgidCli([...argv, '--json']);
        assert.equal(response.exitCode, 0, response.stderr);
        const body = JSON.parse(response.stdout);
        assert.equal(body.id, id);
        assert.deepEqual(body.cell, expected);
      }
    }
  }
  assert.equal(attempts, 0);
  t.diagnostic('7 pinned coordinates, both ID widths, 28 CLI calls, 7 WASM cells, no network attempts');
});
