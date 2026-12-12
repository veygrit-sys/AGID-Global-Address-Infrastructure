#!/usr/bin/env python3
"""Rebuild the offline marine labels from checksum-pinned sources (Python 3, GDAL/OGR and GEOS).

    python3 scripts/build-global-marine-labels.py

Use --input-dir DIR for a fully offline rebuild. Supply the Natural Earth GeoJSON
under its original filename and the Catalogue of Life files under <MRGID>.geojson.
The source manifest records every checksum, feature selection and derived boundary.
The output manifest and its sibling global-marine-labels/ directory are one catalog.
"""
import argparse
import hashlib
import json
import math
import urllib.request
from pathlib import Path

from osgeo import ogr


SCRIPTS = Path(__file__).resolve().parent
NE_KEY = 'natural-earth-marine-v5.1.2'
NE_FILE = 'ne_10m_geography_marine_polys.geojson'
SEA_KEY = 'seavox-v19'
BAY_KEY = 'mrWorldBayGulf'
TURKEY_KEY = 'seavox-v19-turkish-display'
LAYERS = {SEA_KEY: 'MarineRegions:seavox_v19', BAY_KEY: 'MarineRegions:world_bay_gulf'}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def read_feature_file(directory, filename, url, checksum):
    if directory:
        raw = (directory / filename).read_bytes()
    else:
        with urllib.request.urlopen(url, timeout=120) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError(f'Source checksum mismatch: {filename}')
    return json.loads(raw)


def point_geometry(coordinates):
    point = ogr.Geometry(ogr.wkbPoint)
    point.AddPoint_2D(*coordinates)
    return point


def polygon_parts(geometry):
    if geometry['type'] == 'Polygon':
        return [geometry['coordinates']]
    if geometry['type'] == 'MultiPolygon':
        return geometry['coordinates']
    raise ValueError(f"Expected polygon geometry, got {geometry['type']}")


def source_ring_part(rings):
    for ring in rings:
        if len(ring) < 4 or ring[0] != ring[-1]:
            raise ValueError('Unclosed polygon ring')
        if any(abs(a[0] - b[0]) > 180 for a, b in zip(ring, ring[1:])):
            raise ValueError('Source polygon must be split at the antimeridian')
    shape = ogr.CreateGeometryFromJson(compact({'type': 'Polygon', 'coordinates': rings}))
    if not shape.IsValid() or shape.Area() <= 0:
        raise ValueError('Invalid source polygon')
    west, east, south, north = shape.GetEnvelope()
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError('Invalid polygon extent')
    return shape, {'bounds': [west, south, east, north], 'rings': rings}


def named_area(identifier, name, source, geometry, representative=None):
    shapes, parts = zip(*(source_ring_part(rings) for rings in polygon_parts(geometry)))
    largest = max(shapes, key=lambda g: g.Area())
    inside = largest.PointOnSurface()
    point = representative or [round(inside.GetX(), 7), round(inside.GetY(), 7)]
    if not any(shape.Contains(point_geometry(point)) for shape in shapes):
        raise ValueError(f'{identifier} has no verified interior representative')
    feature = {'id': identifier, 'name': name, 'source': source, 'representative': point, 'parts': parts}
    return feature, shapes


def mouth_half_plane(line, anchor):
    # Ten degrees safely spans the entire source Marmara polygon in every
    # direction. Only the side of this line containing the strait is retained.
    (x, y), (x1, y1) = line
    dx, dy = x1 - x, y1 - y
    length = math.hypot(dx, dy)
    dx, dy = dx / length, dy / length
    tx, ty = -dy, dx
    if (anchor[0] - x) * tx + (anchor[1] - y) * ty < 0:
        tx, ty = -tx, -ty
    corners = [[x - 10 * dx, y - 10 * dy], [x + 10 * dx, y + 10 * dy], 
               [x + 10 * (dx + tx), y + 10 * (dy + ty)], [x + 10 * (tx - dx), y + 10 * (ty - dy)]]
    return ogr.CreateGeometryFromJson(compact({'type': 'Polygon', 'coordinates': [corners + corners[:1]]}))


def cut_strait(water, record):
    # Retain the connected water component between the two documented mouths.
    anchor = record['representative']
    cut = water.Clone()
    for limit in record['limits']:
        if limit['kind'] == 'meridian':
            lon, lat = limit['longitude'], limit['lightLatitude']
            line = [(lon, lat - 1), (lon, lat + 1)]
        else:
            line = limit['endpoints']
        cut = cut.Intersection(mouth_half_plane(line, anchor))
    components = [cut] if cut.GetGeometryName() == 'POLYGON' else list(cut)
    matches = [part for part in components if part.Contains(point_geometry(anchor))]
    if len(matches) != 1:
        raise ValueError(f"Ambiguous strait cut for {record['name']}")
    for label, coords, expected, _source in record['controls']:
        if bool(matches[0].Contains(point_geometry(coords))) != expected:
            raise ValueError(f"Failed independent control for {record['name']}: {label}")
    return json.loads(matches[0].ExportToJson())


def overlaps(a, b):
    aw, ae, asouth, an = a.GetEnvelope()
    bw, be, bs, bn = b.GetEnvelope()
    return aw <= be and bw <= ae and asouth <= bn and bs <= an


def assign_visible_points(records):
    # Match the runtime precedence: smallest full polygon area first, then ID.
    # A parent's initial point can be inside a smaller named bay. Move only that
    # representative into the portion that will actually display the parent name.
    ranked = sorted(records, key=lambda row: (sum(g.Area() for g in row[1]), row[0]['id']))
    previous = []
    for feature, shapes in ranked:
        point = point_geometry(feature['representative'])
        preceding = [g for g in previous if any(overlaps(g, parent) for parent in shapes)]
        if any(g.Intersects(point) for g in preceding):
            available = list(shapes)
            # Subtract each overlapping area at most once, including holes.
            for blocker in preceding:
                available = [piece.Difference(blocker) if overlaps(piece, blocker) else piece
                             for piece in available if not piece.IsEmpty()]
            available = [piece for piece in available if not piece.IsEmpty() and piece.Area() > 0]
            if not available:
                raise ValueError(f"Fully covered marine label: {feature['name']}")
            p = max(available, key=lambda g: g.Area()).PointOnSurface()
            coords = [round(p.GetX(), 7), round(p.GetY(), 7)]
            point = point_geometry(coords)
            if not any(g.Contains(point) for g in shapes) or any(g.Intersects(point) for g in preceding):
                raise ValueError(f"Could not select an unambiguous interior for {feature['name']}")
            feature['representative'] = coords
        previous.extend(shapes)


def build(directory, manifest):
    sources = manifest['sources']
    nmeta = sources[NE_KEY]
    ne_url = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{nmeta['release']}/geojson/{NE_FILE}"
    ne = read_feature_file(directory, NE_FILE, ne_url, nmeta['sha256'])
    marine = manifest['marineRegions']
    straits = manifest['turkishStraits']
    replaced = {r['replaces'] for r in [*marine.values(), *straits.values()] if 'replaces' in r}
    names = manifest['naturalEarthNames']
    if not replaced.issubset({f'ne:{i}' for i in names}):
        raise ValueError('Unknown Natural Earth replacement')
    seen = set()
    records = []
    for feature in ne['features']:
        number = str(feature['properties']['ne_id'])
        identifier = f'ne:{number}'
        if number not in names or identifier in replaced:
            continue
        if number in seen:
            raise ValueError(f'Duplicate Natural Earth ID {number}')
        seen.add(number)
        records.append(named_area(identifier, names[number], NE_KEY, feature['geometry']))
    if len(seen) + len(replaced) != len(names):
        raise ValueError('A selected Natural Earth feature is missing')
    commit = manifest['marineRegionsCommit']
    base = f'https://raw.githubusercontent.com/CatalogueOfLife/col-gazetteers/{commit}/mrgid/features'

    def marine_feature(number, sha256, source):
        filename = f'{number}.geojson'
        f = read_feature_file(directory, filename, f'{base}/{filename}', sha256)
        if str(f['properties']['mrgid']) != number or f['properties']['source'] != LAYERS[source]:
            raise ValueError(f'Marine Regions source mismatch for {number}')
        return f

    for number, record in marine.items():
        source = record.get('source', SEA_KEY)
        f = marine_feature(number, record['sha256'], source)
        records.append(named_area(f'mrgid:{number}', record['name'], source, f['geometry'], 
                                  record.get('representative')))
    marmara = marine_feature('24087', sources[TURKEY_KEY]['sha256'], SEA_KEY)
    water = ogr.CreateGeometryFromJson(compact(marmara['geometry']))
    for identifier, record in straits.items():
        geom = cut_strait(water, record)
        records.append(named_area(identifier, record['name'], TURKEY_KEY, geom, record['representative']))
    areas = [area for area, _ in records]
    if len(set(x['id'] for x in areas)) != len(areas) or len(set(x['name'] for x in areas)) != len(areas):
        raise ValueError('Duplicate marine ID or name')
    # Some general-purpose interior points fall on coarse coastline ambiguities.
    # When a water point has been checked through the issuing resolver, prefer it.
    overrides = manifest.get('representativeOverrides', {})
    by_id = {feature['id']: (feature, shapes) for feature, shapes in records}
    for identifier, coords in overrides.items():
        feature, shapes = by_id[identifier]
        if not any(shape.Contains(point_geometry(coords)) for shape in shapes):
            raise ValueError(f'Selected water point is outside {identifier}')
        feature['representative'] = coords
    assign_visible_points(records)
    for identifier, coords in overrides.items():
        if by_id[identifier][0]['representative'] != coords:
            raise ValueError(f'Selected water point is obscured for {identifier}')
    areas.sort(key=lambda a: a['id'])
    return sources, areas


# Keep each precached asset well below the production service worker's size limit.
# A complete coordinate ring is indivisible; its order also identifies island holes.
RING_PACK_BYTES = 440_000


def write_catalog(output, sources, areas):
    directory = output.parent / 'global-marine-labels'
    directory.mkdir(parents=True, exist_ok=True)
    packs = [[]]
    pack_bytes = 3  # '[', ']', final newline
    headers = []
    for area in areas:
        parts = []
        for part in area['parts']:
            ranges = []
            for ring in part['rings']:
                encoded = compact(ring)
                size = len(encoded.encode('utf-8'))
                if size + 3 > RING_PACK_BYTES:
                    raise ValueError(f"A single ring of {area['name']} exceeds the pack limit")
                if packs[-1] and pack_bytes + 2 + size > RING_PACK_BYTES:
                    packs.append([])
                    pack_bytes = 3
                current = packs[-1]
                index = len(packs) - 1
                if not ranges or ranges[-1][0] != index:
                    ranges.append([index, len(current), len(current)])
                pack_bytes += size + (2 if current else 0)  # comma and newline
                current.append(encoded)
                ranges[-1][2] += 1
            parts.append({'bounds': part['bounds'], 'ringRanges': ranges})
        headers.append({**area, 'parts': parts})

    imports = []
    names = []
    files = set()
    for index, rings in enumerate(packs):
        filename = f'rings-{index:02d}.json'
        path = directory / filename
        files.add(path)
        path.write_text('[' + ',\n'.join(rings) + ']\n', encoding='utf-8')
        variable = f'pack{index}'
        imports.append(f"import {variable} from './{filename}';")
        names.append(variable)
    module = '// Generated by scripts/build-global-marine-labels.py.\n' + '\n'.join(imports)
    module += '\n\nexport const marineRingPacks: number[][][][] = [' + ', '.join(names) + '];\n'
    (directory / 'index.ts').write_text(module, encoding='utf-8')
    contents = '{"sources":' + compact(sources) + ',"areas":[\n' + ',\n'.join(map(compact, headers)) + '\n]}\n'
    output.write_text(contents, encoding='utf-8')
    for obsolete in directory.glob('rings-*.json'):
        if obsolete not in files and obsolete.stem[6:].isdigit():
            obsolete.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path)
    parser.add_argument('--output', type=Path, default=SCRIPTS.parent / 'src/data/globalMarineLabels.json')
    args = parser.parse_args()
    manifest = json.loads((SCRIPTS / 'global-marine-label-sources.json').read_text(encoding='utf-8'))
    sources, areas = build(args.input_dir, manifest)
    write_catalog(args.output, sources, areas)


if __name__ == '__main__':
    main()
