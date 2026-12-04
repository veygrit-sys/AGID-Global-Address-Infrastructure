"""Reproduce the eligible scheduled airport panel from the pinned OurAirports CSV."""
import csv
import hashlib
import re
import sys
from pathlib import Path

source = Path(sys.argv[1])
expected = '6daf3cc78c5406332644d1240664c9dc61102306640e2fcffbe553b66f892407'
if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
    raise ValueError('Unexpected airport source edition')
eligible = []
with source.open(encoding='utf-8-sig', newline='') as stream:
    for row in csv.DictReader(stream):
        country = row['iso_country']
        if (row['type'] in ('large_airport', 'medium_airport') and row['scheduled_service'] == 'yes'
                and re.fullmatch('[A-Z]{2}', country) and country != 'XK'):
            eligible.append((country, row['ident'], row['latitude_deg'], row['longitude_deg']))
print('# OurAirports a61474221b74d1acec6871f8fd18303127723c98; ISO country, airport ident, latitude, longitude')
for entry in sorted(eligible):
    print(*entry, sep='\t')
