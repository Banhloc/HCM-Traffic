"""Run next to extracted files with Python 3.11 or pass a ZIP as the only argument."""
import csv
from datetime import date, timedelta
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def verify(files):
    hashes = json.loads(files['SHA256.json'])
    if set(files) != set(hashes) | {'SHA256.json'}:
        raise ValueError('Unexpected file list')
    for name, h in hashes.items():
        if sha256(files[name]).hexdigest() != h:
            raise ValueError(name)

    def rows(name, delimiter=','):
        return list(csv.DictReader(StringIO(files[name].decode('utf-8-sig')), delimiter=delimiter))

    dates = {(date(2026,11,19)+timedelta(i)).isoformat() for i in range(15)} - {'2026-11-23'}
    routes = json.loads(files['routes.json'])
    times = [f'{16+i//12:02}:{i%12*5:02}' for i in range(37)]
    expected = set(product(dates, times, routes))
    records = rows('observations_full.csv')
    compact = rows('observations.csv')
    columns = [r['column'] for r in rows('dictionary.tsv','\t')]
    if len(set(columns)) != 83 or set(records[0]) != set(columns) or list(compact[0]) != columns[:15]:
        raise ValueError('Schema')
    if len(records) != 6734 or len(compact) != 6734 or len(routes) != 13:
        raise ValueError('Size')
    if {(r['local_date'],r['time_slot'],r['segment_direction_id']) for r in records} != expected:
        raise ValueError('Train grid')
    by_id = {r['observation_id']:r for r in compact}
    if len(by_id) != 6734 or {r['observation_id'] for r in records} != by_id.keys():
        raise ValueError('IDs')
    for r in records:
        if by_id[r['observation_id']] != {k:r[k] for k in columns[:15]}:
            raise ValueError('Inconsistent CSVs')
    for name in ('daily_manifest.csv', 'quality_by_route_day.csv','slot_exceptions.csv','calendar.csv'):
        for r in rows(name):
            day = r.get('date',r.get('local_date'))
            if r.get('split','train')!='train' or day not in dates and not (
                    name=='calendar.csv' and day=='2026-11-23' and r['status']=='missing_day'):
                raise ValueError('Outside train: '+name)
    print('OK: SHA-256, train only, 14 days, 6734 rows, 83/15 columns')


if __name__ == '__main__':
    if len(sys.argv) == 2:
        with ZipFile(sys.argv[1]) as package:
            if len(package.namelist()) != len(set(package.namelist())):
                raise ValueError('Duplicate members')
            verify({name:package.read(name) for name in package.namelist()})
    else:
        base = Path(__file__).resolve().parent
        verify({name:(base/name).read_bytes() for name in
                [*json.loads((base/'SHA256.json').read_bytes()), 'SHA256.json']})
