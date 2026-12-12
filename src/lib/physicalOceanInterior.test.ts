import assert from 'node:assert/strict';
import test from 'node:test';
import { isPhysicalOceanInterior } from './physicalOceanInterior';

test('positive evidence covers offshore points in several oceans and coastal windows', () => {
  const waters = [
    [65.8, -168.5], [-5.88, 105.8], [-10.35, 142.5], [-14, 138],
    [5, 2], [37.4, -76.05], [-22.815, -43.15], [-59, -64.69], [-20, -125],
  ];
  for (const [lat, lon] of waters) {
    assert.equal(isPhysicalOceanInterior(lat, lon), true, String([lat, lon]));
    assert.equal(isPhysicalOceanInterior(lat, lon + 360), true, String([lat, lon + 360]));
  }
});

test('land, inland water and insufficient evidence do not receive positive ocean evidence', () => {
  const omitted = [
    [35.6812, 139.7671], [41.0082, 28.9784], [40.7128, -74.006],
    [65.773, -169.061], [47.7, -87.3], [NaN, 0], [0, Infinity], [91, 0],
  ];
  for (const [lat, lon] of omitted) {
    assert.equal(isPhysicalOceanInterior(lat, lon), false, String([lat, lon]));
  }
});

test('narrow-feature windows require the corroborating feature and retain shores', () => {
  const cases = [
    { id: 'mrgid:3725', lat: 41.12, lon: 29.075 },
    { id: 'mrgid:3721', lat: 40.14901666666667, lon: 26.389516666666665 },
    { id: 'mrgid:24222', lat: 53.1954175, lon: -4.2153138 },
    { id: 'mrgid:24225', lat: 53.369671, lon: -2.9771605 },
    { id: 'mrgid:24190', lat: 54.6420955, lon: -1.1164904 },
    { id: 'mrgid:19179', lat: 32.661059, lon: -117.1373537 },
    { id: 'mrgid:19885', lat: -9.5210326742, lon: 147.2707771719 },
  ];
  for (const { id, lat, lon } of cases) {
    assert.equal(isPhysicalOceanInterior(lat, lon, id), true, id);
    assert.equal(isPhysicalOceanInterior(lat, lon, 'unrelated'), false, id);
  }
  // The published survey control differs from Natural Earth here, even before erosion.
  assert.equal(isPhysicalOceanInterior(41.11921666666667, 29.0829, 'mrgid:3725'), false);
  assert.equal(isPhysicalOceanInterior(40.15, 26.405, 'mrgid:3721'), false);
  assert.equal(isPhysicalOceanInterior(41.1192, 29.101, 'mrgid:3725'), false);
});

test('hemisphere packs reconstruct every row of the verified physical mask', async () => {
  const { createHash } = await import('node:crypto');
  const { default: metadata } = await import('../data/physicalOceanInterior.json');
  const { default: northRows } = await import('../data/physical-ocean-interior/north-rows.json');
  const { default: southRows } = await import('../data/physical-ocean-interior/south-rows.json');
  const grids = metadata.grids.map(grid => grid.rowRuns ? grid : {
    ...grid, rowRuns: northRows.concat(southRows),
  });
  const digest = createHash('sha256').update(JSON.stringify({ grids }) + '\n').digest('hex');
  // Canonical JS representation of the unsplit, source-verified mask.
  assert.equal(digest, '93c7823ca5170015edaf4dd37bd2511ace94e32371b698f6d3a8700a00e6b8af');
});
