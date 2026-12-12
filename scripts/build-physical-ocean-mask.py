"""Build a positive-only ocean-interior mask with GDAL 3 and NumPy.

Run with /usr/bin/python3 scripts/build-physical-ocean-mask.py INPUT_DIR OUTPUT.
Supply the two verified .shp files from Natural Earth's natural-earth-vector
v5.1.2 tag, directory 10m_physical. Distribution and usage terms:
https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/10m_physical
https://www.naturalearthdata.com/about/terms-of-use/ (public domain).
GDAL can regenerate missing .shx indices. Source and output use WGS84 lon/lat.
Only ocean interiors are encoded. Omitted cells mean "no evidence".
"""
import argparse
import base64
from bisect import bisect_left
import hashlib
import json
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr

SOURCE = {
    'ne_10m_ocean': 'bb5ae1e0922b02e61e14f6d562fc2299db4bef5ca36c1008b1a8e7ddf9da6410',
    'ne_10m_minor_islands': 'efc446b18c3496c88ccec8cfe937f1af3f3f8c2dd1b63d9722a153b0744f0b48',
}
# All bounds are aligned to both pixel grids. At coarser scale shorelines use
# 1/64 degree cells. Selected island-rich channels, estuaries and coasts use
# 1/128 degree, with the same full-cell and neighbor exclusion at both scales.
INSETS = [
    (-13, 48, 14, 62),
    (-172, 64, -166, 68), (25, 39, 30, 42), (104, -8, 108, -5),
    (140, -12, 145, -9), (135, -18, 143, -11), (-78, 36, -75, 40),
    (-44, -24, -42, -22), (0, 4, 6, 7),
]


# These outward-rounded windows encompass separately mapped SeaVoX features.
# Fine lookup also requires containment in the matching catalogue polygon.
# Ordering is from highest to lowest resolution.
FINE_INSETS = [
    ('mrgid:3725', (28.9375, 40.9375, 29.1875, 41.2500)),  # Bosporus
    ('mrgid:3721', (26.1250, 39.9375, 26.8125, 40.5000)),  # Dardanelles
    ('mrgid:24222', (-4.3750, 53.0625, -3.9375, 53.3125)),  # Menai Strait
    ('mrgid:24225', (-3.0625, 53.2500, -2.6250, 53.5000)),  # Mersey Estuary
    ('mrgid:24190', (-1.2500, 54.5625, -1.0000, 54.7500)),  # Tees Bay
    ('mrgid:19179', (-117.2500, 32.5625, -117.0625, 32.7500)),  # San Diego Bay
    ('mrgid:19885', (147.1875, -9.5625, 147.3125, -9.4375)),  # Bootless Inlet
]


def source_layer(directory, name):
    path = directory / f'{name}.shp'
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE[name]:
        raise ValueError(f'Source checksum mismatch: {path}')
    return ogr.Open(str(path))


def shore_lines(ocean):
    dataset = ogr.GetDriverByName('Memory').CreateDataSource('')
    out = dataset.CreateLayer('coast', geom_type=ogr.wkbUnknown)
    for feature in ocean:
        boundary = feature.GetGeometryRef().Boundary()
        item = ogr.Feature(out.GetLayerDefn())
        item.SetGeometry(boundary)
        out.CreateFeature(item)
    ocean.ResetReading()
    return dataset


def put_uint(output, value):
    while value >= 128:
        output.append(128 | (value & 127))
        value >>= 7
    output.append(value)


def encode_runs(mask):
    # Store only transitions of true cell runs, delta-encoded across each row.
    # Equal consecutive rows share a single string.
    rows = []
    starts = []
    previous = None
    for index, row in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.pad(row.astype('int8'), (1, 1))))
        data = bytearray()
        last = 0
        for edge in edges:
            edge = int(edge)
            put_uint(data, edge - last)
            last = edge
        encoded = base64.b64encode(data).decode('ascii')
        if encoded != previous:
            starts.append(index)
            rows.append(encoded)
            previous = encoded
    return starts, rows


def generate(bounds, scale, ocean, coastline, islands):
    west, south, east, north = bounds
    width, height = round((east - west) * scale), round((north - south) * scale)
    raster = gdal.GetDriverByName('MEM').Create('', width, height, 1, gdal.GDT_Byte)
    raster.SetGeoTransform((west, 1 / scale, 0, north, 0, -1 / scale))
    band = raster.GetRasterBand(1)
    band.Fill(0)
    for layer, burn, options in [(ocean, 1, []), (coastline, 0, ['ALL_TOUCHED=TRUE']),
                                  (islands, 0, ['ALL_TOUCHED=TRUE'])]:
        layer.ResetReading()
        gdal.RasterizeLayer(raster, [1], layer, burn_values=[burn], options=options)
    water = band.ReadAsArray()
    # Require a full 3x3 all-ocean neighborhood after removing every shore
    # pixel touched. Window edges have no proof beyond them in this grid.
    valid = np.zeros_like(water)
    middle = valid[1:-1, 1:-1]
    middle[:] = 1
    for dy in range(3):
        for dx in range(3):
            np.bitwise_and(middle, water[dy:height-2+dy, dx:width-2+dx], out=middle)
    starts, rows = encode_runs(valid)
    return {'bounds': bounds, 'scale': scale, 'rowStarts': starts, 'rowRuns': rows}


def write_packs(output, grids):
    # Keep each web precache asset below the JS chunk budget. Run indices stay
    # global to preserve rows that cross a latitude-band boundary.
    worldwide = grids[-1]
    runs = worldwide.pop('rowRuns')
    equator_row = worldwide['bounds'][3] * worldwide['scale']
    split = bisect_left(worldwide['rowStarts'], equator_row)
    directory = output.parent / 'physical-ocean-interior'
    directory.mkdir(parents=True, exist_ok=True)
    for filename, value in [('north-rows.json', runs[:split]), ('south-rows.json', runs[split:])]:
        (directory / filename).write_text(json.dumps(value, separators=(',', ':')) + '\n')
    output.write_text(json.dumps({'grids': grids}, separators=(',', ':')) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input_dir', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    gdal.UseExceptions()
    ogr.UseExceptions()
    gdal.SetConfigOption('SHAPE_RESTORE_SHX', 'YES')
    datasets = [source_layer(args.input_dir, name) for name in SOURCE]
    ocean, islands = [ds.GetLayer(0) for ds in datasets]
    coast = shore_lines(ocean)
    grids = []
    for feature, bounds in FINE_INSETS:
        fine = generate(bounds, 1024, ocean, coast.GetLayer(0), islands)
        fine['requiredLabel'] = feature
        grids.append(fine)
    grids.extend(generate(b, 128, ocean, coast.GetLayer(0), islands) for b in INSETS)
    grids.append(generate((-180, -90, 180, 90), 64, ocean, coast.GetLayer(0), islands))
    write_packs(args.output, grids)


if __name__ == '__main__':
    main()
