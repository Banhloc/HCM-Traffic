"""Validate without correcting, filtering, imputing or deriving any predictors."""
import csv
from datetime import date, datetime, timedelta, timezone
from itertools import product
import json
import math

from audit import digest, folder, require, STUDY, REGISTRY
from fetch import HERE

ICT = timezone(timedelta(hours=7))
DAYS = [(date(2026, 11, 19) + timedelta(days=i)).isoformat() for i in range(25)]
GAP = '2026-11-23'
SLOTS = [f'{16+i//12:02d}:{i%12*5:02d}' for i in range(37)]
ROUTES = json.loads((HERE / 'routes.json').read_bytes())
DICT = list(csv.DictReader((HERE / 'dictionary.tsv').read_text(encoding='utf8').splitlines(), delimiter='\t'))
FIELDS = {r['column']: r['type'] for r in DICT}
SMALL = list(FIELDS)[:15]
FULL = sorted(FIELDS.keys() - {'study_id'}) + ['study_id']
require(len(ROUTES) == 13 and len(DICT) == len(FIELDS) == 83, 'reference schema')
GRID = set(product(SLOTS, ROUTES))
POLICY = '817c7c92ccc717bb9653c1e3eff703d7a26eef82e14932a7492ffba1e9febd3e'


def split(day):
    require(day in DAYS, day)
    return 'train' if day <= '2026-12-03' else 'validation' if day <= '2026-12-09' else 'test'


def read_csv(path, columns, sha):
    require(digest(path.read_bytes()) == sha, path)
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == columns, f'Schema {path}')
        rows = list(reader)
    require(len(rows) == len(GRID), path)
    require(all(None not in r and None not in r.values() for r in rows), path)
    return rows


def check_types(row):
    for col, kind in FIELDS.items():
        v = row[col]
        if not v:
            continue
        if kind == 'float':
            x = float(v)
            require(math.isfinite(x), col)
            if col.endswith('_coverage') or col in ('ci', 'ci_raw'):
                require(-1e-9 <= x <= 1 + 1e-9, col)
            elif col != 'weather_gap_s':
                require(x >= 0, col)
        elif kind == 'int':
            require(int(v) >= 0, col)
        elif kind == 'bool':
            require(v in ('true', 'false'), col)
        elif kind == 'datetime':
            require(datetime.fromisoformat(v).tzinfo is not None, col)


def validate(row):
    day = row['date']
    path = folder(row)
    proof = json.loads((path / 'audit.json').read_bytes())
    require(proof['source'] == row, 'source mismatch')
    info = proof['checks']
    small = read_csv(path / 'observations.csv', SMALL, info['small_sha256'])
    full = read_csv(path / 'observations_full.csv', FULL, info['full_sha256'])
    by_id = {r['observation_id']: r for r in small}
    ids = {r['observation_id'] for r in full}
    require(len(ids) == len(GRID) and '' not in ids and ids == by_id.keys(), day + ' ids')
    require({(r['time_slot'], r['segment_direction_id']) for r in full} == GRID, day + ' grid')
    snaps = {datetime.fromisoformat(s['scheduled_at']).astimezone(ICT).isoformat(): s
             for s in proof['slots']}
    require(set(snaps) == {f'{day}T{slot}:00+07:00' for slot in SLOTS}, day + ' inventory')
    wd = date.fromisoformat(day).isoweekday()
    constants = dict(local_date=day, study_id=STUDY, registry_version=REGISTRY,
                     graph_version='09763400d0887076fc48', collection_kind='scheduled',
                     day_of_week=str(wd), day_type='weekday' if wd <= 5 else 'weekend',
                     schema_version='2.0-relative-ci', scientific_release='false',
                     source_contract_version='orbis_relative_ci_contract_v2')
    for r in full:
        check_types(r)
        require(by_id[r['observation_id']] == {k:r[k] for k in SMALL}, day + ' common fields')
        require(all(r[k] == v for k,v in constants.items()), day + ' version/calendar')
        route = r['segment_direction_id']
        require(route == r['segment_id'] + '__' + r['direction_id'] and
                r['road_name'] == ROUTES[route]['road_name'] and
                math.isclose(float(r['segment_length_m']), ROUTES[route]['length_m']), route)
        stamp = day + 'T' + r['time_slot'] + ':00+07:00'
        require(r['scheduled_at'] == stamp, stamp)
        snap = snaps[stamp]
        require(r['source_snapshot_id'] == (snap['snapshot_id'] or ''), stamp + ' raw link')
        missed = snap['status'] == 'missed'
        require(r['processing_policy_sha256'] == ('' if missed else POLICY), stamp + ' policy')
        if missed:
            require(not any(r[k] for k in MEASURES) and 'MISSING_CAPTURE' in r['quality_reason_codes'], stamp)
        require((r['ci_ready'] == 'true') == bool(r['ci']), 'CI readiness')
        for k, cover in [('ci','target_valid_coverage'), ('current_speed_kmh','absolute_speed_coverage')]:
            if r[k]:
                require(float(r[cover]) >= 0.95 - 1e-9, cover)
    stats = counts(full)
    events = [dict(local_date=day, time_slot=t[11:16], status=s['status'])
              for t,s in snaps.items() if s['status'] != 'complete']
    return small, full, dict(**row, split=split(day), **info, **stats), events


MEASURES = ['current_speed_kmh','ci','precipitation_mm','weather_code']


def counts(rows):
    return dict(rows=len(rows), speed_nonnull=sum(bool(r['current_speed_kmh']) for r in rows),
                ci_nonnull=sum(bool(r['ci']) for r in rows),
                weather_complete=sum(bool(r['precipitation_mm'] and r['weather_code']) for r in rows),
                all_three_complete=sum(all(r[k] for k in MEASURES) for r in rows))
