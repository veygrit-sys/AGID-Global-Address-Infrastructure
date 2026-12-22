import assert from 'node:assert/strict';
import test from 'node:test';
import { displayAGID } from './seaReference';
import { isWebGLStartupFailure, parseGridQuery } from './gridFallback';

test('handle WebGL startup errors only, including structured MapLibre messages', () => {
  for (const message of ['Failed to initialize WebGL', '{"message":"Failed to initialize WebGL"}']) {
    assert.equal(isWebGLStartupFailure(new Error(message)), true);
  }
  for (const error of [null, new Error('404 tile'), new Error('Invalid style'), new Error('offline')]) {
    assert.equal(isWebGLStartupFailure(error), false);
  }
});

test('coordinate order, AGID16 identity and cell provenance', () => {
  const pin = parseGridQuery('35.681236, 139.767125')!;
  assert.equal(pin.id, 'JP05AV8TJGHD');
  const cell = parseGridQuery('jp05-av8t-jghd-1meq')!;
  assert.equal(cell.id, 'JP05AV8TJGHD1MEQ');
  assert.equal(cell.coordinateSource, 'cell');
  assert.deepEqual(cell.polygon, pin.polygon);
  assert.deepEqual(parseGridQuery(pin.id)?.polygon, cell.polygon);
  assert.equal(parseGridQuery('43.0687,141.3508')?.id, 'JP0KXTP57XRZ');
});

test('reject bad coordinates and invalid codes without a remote search', () => {
  for (const s of ['', ',', '1,', '90,181', '-91,0', '1,2,3', '0x10,0', 'NaN,0', 'JP05AV8TJGHD1MER']) {
    assert.equal(parseGridQuery(s), null, s);
  }
  assert.ok(parseGridQuery('90,0'));
  assert.equal(parseGridQuery('0,-180')?.id, parseGridQuery('0,180')?.id);
});

test('2D labels round-trip through the shared land and marine display format', () => {
  for (const [input, expected] of [
    ['43.0687,141.3508', 'JP0KXTP57XRZ'],
    ['57,3', '0GRP5EKET3 / 1S0001'],
  ]) {
    const point = parseGridQuery(input)!;
    const label = displayAGID(point);
    assert.equal(label, expected);
    const cell = parseGridQuery(label)!;
    assert.equal(cell.coordinateSource, 'cell');
    assert.equal(cell.id, point.id);
    assert.equal(displayAGID(cell), label);
  }
});
