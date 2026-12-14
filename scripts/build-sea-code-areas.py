"""Bind issued sea codes to the existing open map sources. Python 3, standard library only."""
import argparse
import csv
import hashlib
import json
from io import TextIOWrapper
from zipfile import ZipFile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'src/data'
REGISTRY = ROOT / 'data/marine-registry/issued_codes_20261213.csv'
NATURAL_EARTH = 'natural-earth-marine-v5.1.2'
# The Celtic Sea has a SeaVoX feature in the existing marine label catalogue.
CATALOGUE_IDS = {2960856: 'mrgid:24208'}


def collect_areas(raw, catalogue):
    source = catalogue['sources'][NATURAL_EARTH]
    if hashlib.sha256(raw).hexdigest() != source['sha256']:
        raise ValueError('Unexpected Natural Earth marine polygon edition')
    by_name = {}
    for feature in json.loads(raw)['features']:
        name = feature['properties']['name_en']
        by_name.setdefault(name, []).append(feature)

    with REGISTRY.open(encoding='utf-8-sig', newline='') as file:
        records = list(csv.DictReader(file))
    if len({r['海コード'] for r in records}) != len(records):
        raise ValueError('Duplicate sea code')
    with ZipFile(REGISTRY.with_name('world_marine_names_20261213.zip')) as names:
        with names.open('registry.csv') as entries:
            points = {r['海コード']: r for r in csv.DictReader(TextIOWrapper(entries, encoding='utf-8-sig'))
                      if r['海コード']}
    if set(points) != {r['海コード'] for r in records}:
        raise ValueError('Issued codes and name index differ')
    areas = []
    for record in records:
        name = record['原名']
        gid = int(record['GeoNames ID'])
        code = record['海コード']
        point = points[code]
        if len(code) != 6 or int(point['GeoNames ID']) != gid or point['原名'] != name:
            raise ValueError(f'Inconsistent registry record for {code}')
        area = dict(id=code, name=name, geonamesId=gid, ocean=record['大洋'],
                    lat=float(point['代表緯度']), lon=float(point['代表経度']))
        if gid in CATALOGUE_IDS:
            label, = [a for a in catalogue['areas'] if a['id'] == CATALOGUE_IDS[gid]]
            if label['name'] != name:
                raise ValueError(f'Unexpected source label for {name}')
            area.update(source=label['source'], featureId=label['id'], parts=[])
        else:
            # Require a unique source match. Runtime lookups use codes and geometry.
            feature, = by_name[name]
            shape = feature['geometry']
            polygons = shape['coordinates']
            if shape['type'] == 'Polygon':
                polygons = [polygons]
            elif shape['type'] != 'MultiPolygon':
                raise ValueError(f'Invalid geometry for {name}')
            parts = []
            for rings in polygons:
                if any(ring[0] != ring[-1] for ring in rings):
                    raise ValueError(f'Unclosed ring for {name}')
                xs, ys = zip(*rings[0])
                if max(xs) - min(xs) > 180:
                    raise ValueError(f'Unsplit date line for {name}')
                parts.append(dict(bounds=[min(xs), min(ys), max(xs), max(ys)], rings=rings))
            area.update(source=NATURAL_EARTH, featureId=f"ne:{feature['properties']['ne_id']}", parts=parts)
        areas.append(area)
    return areas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, help='Local copy of ne_10m_geography_marine_polys.geojson')
    args = parser.parse_args()
    catalogue = json.loads((DATA / 'globalMarineLabels.json').read_text(encoding='utf-8'))
    if args.input:
        raw = args.input.read_bytes()
    else:
        release = catalogue['sources'][NATURAL_EARTH]['release']
        url = (f'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{release}/'
               'geojson/ne_10m_geography_marine_polys.geojson')
        with urlopen(url, timeout=90) as response:
            raw = response.read()
    areas = collect_areas(raw, catalogue)
    manifest = dict(registry=REGISTRY.name, areas=areas)
    (DATA / 'seaCodeAreas.json').write_text(
        json.dumps(manifest, ensure_ascii=False, allow_nan=False, separators=(',', ':')) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
