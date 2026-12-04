"""Reproduce one held-out scheduled airport per territory from the pinned OurAirports CSV."""
import csv
import hashlib
import re
import sys
from pathlib import Path

source = Path(sys.argv[1])
expected = '6daf3cc78c5406332644d1240664c9dc61102306640e2fcffbe553b66f892407'
if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
    raise ValueError('Unexpected airport source edition')
selected = {}
with source.open(encoding='utf-8-sig', newline='') as stream:
    for row in csv.DictReader(stream):
        country = row['iso_country']
        if (row['type'] not in ('large_airport', 'medium_airport') or row['scheduled_service'] != 'yes'
                or not re.fullmatch('[A-Z]{2}', country) or country == 'XK'):
            continue
        key = hashlib.sha256(row['ident'].encode('ascii')).digest()
        if country not in selected or key < selected[country][0]:
            selected[country] = (key, row)
print('# OurAirports a61474221b74d1acec6871f8fd18303127723c98; ISO country, airport ident, latitude, longitude')
for country, (_, row) in sorted(selected.items()):
    print(country, row['ident'], row['latitude_deg'], row['longitude_deg'], sep='\t')
