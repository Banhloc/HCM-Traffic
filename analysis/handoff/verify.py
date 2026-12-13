"""Offline train package check. Python 3.11, standard library only."""
import csv
from datetime import date, timedelta
import hashlib
import io
import json
from itertools import product
from pathlib import Path


def verify(files):
    hashes = json.loads(files['SHA256.json'])
    if set(hashes) | {'SHA256.json'} != set(files):
        raise ValueError('File list')
    for k,v in hashes.items():
        if hashlib.sha256(files[k]).hexdigest()!=v:
            raise ValueError(k)

    def rows(name):
        return list(csv.DictReader(io.StringIO(files[name].decode('utf-8-sig'))))

    routes = rows('routes.csv')
    route = {(r['road_name'],r['direction_label']):r['segment_direction_id'] for r in routes}
    if len(routes)!=12 or len(set(route.values()))!=12 or len({k[0] for k in route})!=8:
        raise ValueError('Registry')
    days = {(date(2026,11,19)+timedelta(days=i)).isoformat() for i in range(15)}-{'2026-11-23'}
    times = [f'{16+i//12:02}:{i%12*5:02}' for i in range(37)]
    expected = set(product(days,times,route.values()))
    small = rows('observations.csv')
    ids = {r['observation_id']:r for r in small}
    keys = {(r['local_date'],r['time_slot'],route[r['road_name'],r['direction_label']]) for r in small}
    if len(ids)!=6216 or len(small)!=6216 or keys!=expected or len(small[0])!=15:
        raise ValueError('Train grid')
    if 'observations_full.csv' in files:
        full = rows('observations_full.csv')
        if len(full)!=6216 or len(full[0])!=83 or {r['observation_id'] for r in full}!=ids.keys():
            raise ValueError('Full table')
        for r in full:
            if r['segment_direction_id']!=route[r['road_name'],r['direction_label']] or any(
                    r[k]!=v for k,v in ids[r['observation_id']].items()):
                raise ValueError('Common columns')
    for name in files:
        if name.endswith('.csv'):
            for r in rows(name):
                d = r.get('date',r.get('local_date'))
                if d and d not in days and not (name.startswith('calendar') and d=='2026-11-23'):
                    raise ValueError('Outside train')
                if r.get('split','train')!='train' or ('segment_direction_id' in r and
                                                       r['segment_direction_id'] not in route.values()):
                    raise ValueError('Scope')
    print('OK: 12 routes, 6216 train rows')


if __name__=='__main__':
    p = Path(__file__).parent
    verify({n:(p/n).read_bytes() for n in [*json.loads((p/'SHA256.json').read_bytes()),'SHA256.json']})
