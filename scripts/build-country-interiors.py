#!/usr/bin/env python3
"""Build the offline agreement grid for land country inference (GDAL 3, NumPy)."""
import argparse
import base64
import ctypes
import math
import hashlib
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr, osr

ROOT = Path(__file__).resolve().parents[1]
SCALE = 64
WIDTH, HEIGHT = 360 * SCALE, 180 * SCALE
osr.UseExceptions()
SRS = osr.SpatialReference()
SRS.ImportFromEPSG(4326)
SRS.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
HASHES = {
    'units': '57da82be755f4afccd8f3b14251bb2752f5df1395f47d2d86f817470c4a48862',
    'fieldmaps': '516b48a7c522de4ef8a65007971b417b27b1179264e5372889d4103f1645b9a9',
    'disputes': '9cafef8b7dfb6b164dc58f218f981f4ace9f716f6c03795d4c62d1ac9f3d50f5',
    'rivers': 'bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a',
    'gshhg': '8dbbe7e071e77e9e75f2d639239099ebca8d5c16d6a07df8169729d49f15cf41',
}


def raster(dtype=gdal.GDT_Byte):
    ds = gdal.GetDriverByName('MEM').Create('', WIDTH, HEIGHT, 1, dtype)
    ds.SetProjection(SRS.ExportToWkt())
    ds.SetGeoTransform((-180, 1 / SCALE, 0, 90, 0, -1 / SCALE))
    return ds


def burn(ds, layer, value=0, options=()):
    layer.ResetReading()
    gdal.RasterizeLayer(ds, [1], layer, burn_values=[value], options=list(options))


# Use one scan per original polygon. Re-rasterizing a whole multipolygon for
# each output strip repeatedly scans millions of distant shoreline vertices.
def load_scan():
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp) / 'scan.so'
        subprocess.run(['cc', '-O3', '-std=c99', '-shared', '-fPIC', str(Path(__file__).with_name('country-interior-scan.c')),
                        '-lm', '-o', str(lib)], check=True)
        scan = ctypes.CDLL(str(lib))
    integer = ctypes.c_int
    bytes_ptr = np.ctypeslib.ndpointer(dtype=np.uint8, flags='C_CONTIGUOUS')
    points = np.ctypeslib.ndpointer(dtype=np.float64, flags='C_CONTIGUOUS')
    scan.scan_ring.argtypes = [points, integer, integer, integer, integer, integer, integer, integer, bytes_ptr, bytes_ptr]
    scan.paint_polygon.argtypes = [bytes_ptr, integer, integer, integer, bytes_ptr, integer, integer, ctypes.c_uint8, integer]
    scan.scan_ring.restype = scan.paint_polygon.restype = None
    return scan


SCAN = load_scan()


def paint(geom, owners, edges, code, remove_overlaps):
    if not geom or geom.IsEmpty():
        return
    if geom.GetGeometryName() in ('MULTIPOLYGON', 'GEOMETRYCOLLECTION'):
        for i in range(geom.GetGeometryCount()):
            paint(geom.GetGeometryRef(i), owners, edges, code, remove_overlaps)
        return
    if geom.GetGeometryName() != 'POLYGON':
        raise ValueError('Unexpected polygon source: ' + geom.GetGeometryName())
    west, east, south, north = geom.GetEnvelope()
    left = max(0, math.floor((west + 180) * SCALE) - 1)
    right = min(WIDTH, math.ceil((east + 180) * SCALE) + 1)
    top = max(0, math.floor((90 - north) * SCALE) - 1)
    bottom = min(HEIGHT, math.ceil((90 - south) * SCALE) + 1)
    if right <= left or bottom <= top:
        return
    crossings = np.zeros((bottom-top, right-left), dtype=np.uint8)
    wkb = geom.ExportToWkb(ogr.wkbNDR)
    if int.from_bytes(wkb[1:5], 'little') != 3:
        raise ValueError('Source is not a 2D polygon')
    offset = 9
    for _ in range(geom.GetGeometryCount()):
        n = int.from_bytes(wkb[offset:offset+4], 'little')
        points = np.require(np.frombuffer(wkb, dtype='<f8', count=n*2, offset=offset+4),
                            dtype=np.float64, requirements=['A', 'C'])
        if n >= 2:
            SCAN.scan_ring(points, n, SCALE, WIDTH, HEIGHT, left, top, right-left, crossings, edges)
        offset += 4 + n*16
    SCAN.paint_polygon(owners, WIDTH, top, left, crossings, bottom-top, right-left, code, remove_overlaps)


def political(path, iso, approved, indices):
    source = ogr.Open(str(path))
    layer = source.GetLayer(0)
    owners = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    edges = np.zeros_like(owners)
    for feature in layer:
        code = indices.get(feature[iso], 255)
        if approved is not None and feature['status_cd'] not in approved:
            code = 255
        paint(feature.GetGeometryRef(), owners, edges, code, True)
    owners[(edges != 0) | (owners == 255)] = 0
    return owners


def write_files(grid, codes, output):
    output.mkdir(parents=True, exist_ok=True)
    def save(name, value):
        (output / name).write_text(json.dumps(value, separators=(',', ':')) + '\n', encoding='ascii')
    save('index.json', {'cellsPerDegree': SCALE, 'codes': codes})
    for band in range(6):
        rows = []
        for row in grid[band * HEIGHT // 6:(band + 1) * HEIGHT // 6]:
            # Three bytes per run: exclusive end column (big endian), country index.
            # Gaps are explicit zero runs; uniform empty rows need no bytes.
            if not row.any():
                rows.append('')
                continue
            ends = np.append(np.flatnonzero(row[:-1] != row[1:]) + 1, WIDTH)
            runs = np.empty((len(ends), 3), dtype=np.uint8)
            runs[:, 0], runs[:, 1], runs[:, 2] = ends >> 8, ends & 255, row[ends - 1]
            rows.append(base64.b64encode(runs.tobytes()).decode('ascii'))
        save(f'rows-{band}.json', rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument(name, type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'src/data/country-interiors')
    args = parser.parse_args()
    gdal.UseExceptions()
    ogr.UseExceptions()
    gdal.SetCacheMax(512 * 1024 * 1024)
    for name, expected in HASHES.items():
        with getattr(args, name).open('rb') as src:
            if hashlib.file_digest(src, 'sha256').hexdigest() != expected:
                raise ValueError(f'{name}: unexpected SHA-256')
    units = ogr.Open(str(args.units))
    layer = units.GetLayer(0)
    layer.SetIgnoredFields(['OGR_GEOMETRY'])
    codes = [''] + sorted({f['ISO_A2_EH'] for f in layer
                           if re.fullmatch('[A-Z]{2}', f['ISO_A2_EH']) and f['ISO_A2_EH'] != 'AQ'})
    if len(codes) > 255:
        raise ValueError('Country index exceeds one byte')
    indices = {code: i for i, code in enumerate(codes)}
    print('Comparing the two administrative sources', flush=True)
    print('Reading Natural Earth map units', flush=True)
    ne = political(args.units, 'ISO_A2_EH', None, indices)
    print('Reading FieldMaps map units', flush=True)
    fm = political(args.fieldmaps, 'iso_2', {1, 3, 5, 6}, indices)
    ne[ne != fm] = 0
    del fm
    print('Removing shorelines, inland water, river lines and disputed areas', flush=True)
    dry = np.zeros_like(ne)
    edges = np.zeros_like(ne)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.gshhg) as archive:
        for level in (1, 2):
            stem = f'GSHHS_shp/f/GSHHS_f_L{level}'
            for ext in ('shp', 'shx', 'dbf', 'prj'):
                archive.extract(f'{stem}.{ext}', tmp)
            src = ogr.Open(str(Path(tmp) / f'{stem}.shp'))
            for feature in src.GetLayer():
                paint(feature.GetGeometryRef(), dry, edges, 1 if level == 1 else 0, False)
            src = None
    # A lake edge stays excluded even if a land polygon included the water.
    dry[edges != 0] = 0
    del edges
    exclusions = raster()
    for path in (args.disputes, args.rivers):
        src = ogr.Open(str(path))
        burn(exclusions, src.GetLayer(), 1, options=['ALL_TOUCHED=TRUE'])
    for first in range(0, HEIGHT, 64):
        count = min(64, HEIGHT - first)
        ne[first:first + count][(dry[first:first + count] == 0) |
                                (exclusions.ReadAsArray(0, first, WIDTH, count) != 0)] = 0
    write_files(ne, codes, args.output)
    print(f'{np.count_nonzero(ne)} certified cells in {len(np.unique(ne)) - 1} countries or territories')


if __name__ == '__main__':
    main()
