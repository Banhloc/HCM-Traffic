"""Publish a partitioned snapshot and a deterministic train-only handoff."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from audit import digest, folder, require
from fetch import HERE, ROOT, SOURCES
from report import report
from validate import DAYS, GAP, GRID, SMALL, FULL, counts, split, validate
from verify_train import verify

VERSION = '20261213_v1'
OUT = ROOT / 'data/processed' / VERSION
PACKAGE = ROOT / 'deliverables' / ('phase1_B_train_' + VERSION + '.zip')
PARTS = {'train': 'train', 'validation': 'validation', 'test': 'restricted/test'}
STATIC = ['road_name', 'direction_label', 'road_type', 'segment_length_m', 'lanes_mean',
          'junction_count', 'signal_count']


def csv_file(path, rows, fields=None):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def as_json(path, data):
    path.write_bytes((json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)+'\n').encode())


def checksums(path):
    return {p.relative_to(path).as_posix(): digest(p.read_bytes()) for p in sorted(path.rglob('*'))
            if p.is_file()}


def quality(out, rows):
    # Descriptive quality counts only. Do not learn thresholds from held-out partitions.
    reasons = Counter(code for r in rows for code in r['quality_reason_codes'].split(';') if code)
    csv_file(out / 'quality_codes.csv', [dict(code=k, rows=v) for k,v in sorted(reasons.items())])
    csv_file(out / 'missing_by_column.csv',
             [dict(column=k, empty_cells=sum(r[k]=='' for r in rows)) for k in FULL])
    groups = defaultdict(list)
    for r in rows:
        groups[r['local_date'], r['segment_direction_id']].append(r)
    details, outages = [], []
    for (day, segment), group in sorted(groups.items()):
        codes = Counter(c for r in group for c in r['quality_reason_codes'].split(';') if c)
        summary = counts(group)
        if not summary['speed_nonnull'] and not summary['ci_nonnull']:
            zero = sum(bool(r['geometry_present_coverage']) and float(r['geometry_present_coverage'])==0
                       for r in group)
            outages.append(f"| {day} | {segment} | {group[0]['road_name']} | {zero} | "
                           f"{summary['weather_complete']} | {', '.join(sorted(codes))} |")
        details.append(dict(local_date=day, segment_direction_id=segment, **summary,
                           reason_counts=json.dumps(codes,sort_keys=True)))
    csv_file(out / 'quality_by_route_day.csv', details)
    return outages


def handoff(train, dest):
    # Flat allowlist. Never recurse into snapshot, validation or test.
    names = ['observations.csv', 'observations_full.csv', 'daily_manifest.csv',
             'quality_by_route_day.csv', 'quality_codes.csv', 'missing_by_column.csv',
             'slot_exceptions.csv', 'calendar.csv']
    payload = {name:(train/name).read_bytes() for name in names}
    for name in ('dictionary.tsv', 'TRAIN.md', 'routes.json', 'verify_train.py'):
        payload[name] = (HERE/name).read_bytes().replace(b'\r\n', b'\n')
    hashes = {k:digest(v) for k,v in payload.items()}
    payload['SHA256.json'] = json.dumps(hashes, sort_keys=True, indent=2).encode()
    verify(payload)
    with ZipFile(dest, 'w') as z:
        for name, data in sorted(payload.items()):
            item = ZipInfo(name)
            item.create_system = 0
            z.writestr(item, data, compress_type=ZIP_DEFLATED)


def snapshot(out):
    require([s['date'] for s in SOURCES] == [d for d in DAYS if d!=GAP], 'production dates')
    for k in ('artifact_id','run_id','run_number'):
        require(len({s[k] for s in SOURCES}) == len(SOURCES), k)
    proofs = json.loads((HERE / 'proofs.json').read_bytes())
    ids, static, manifests, calendar = set(), {}, [], []
    all_events, outages = [], []
    for part, rel in PARTS.items():
        dest = out / rel
        dest.mkdir(parents=True)
        compact, full, daily, exceptions, schedule = [], [], [], [], []
        for day in DAYS:
            if split(day) != part:
                continue
            schedule.append(dict(local_date=day, split=part, expected=len(GRID),
                                 exported=0 if day==GAP else len(GRID),
                                 status='missing_day' if day==GAP else 'captured'))
            if day == GAP:
                continue
            source = next(r for r in SOURCES if r['date']==day)
            require(digest((folder(source)/'audit.json').read_bytes()) == proofs[day], day + ' audit')
            small, rows, info, events = validate(source)
            for r in rows:
                key = r['observation_id']
                require(key not in ids, 'duplicate across days')
                ids.add(key)
                features = tuple(r[k] for k in STATIC)
                require(static.setdefault(r['segment_direction_id'], features)==features, 'static drift')
            if manifests:
                for k in ('cumulative_traffic','cumulative_weather'):
                    require(info[k] > manifests[-1][k], 'ledger regression')
            manifests.append(info)
            daily.append(info)
            exceptions.extend(events)
            compact.extend(small)
            full.extend(rows)
        calendar.extend(schedule)
        csv_file(dest/'observations.csv', compact, SMALL)
        csv_file(dest/'observations_full.csv', full, FULL)
        csv_file(dest/'daily_manifest.csv', daily)
        csv_file(dest/'slot_exceptions.csv', exceptions, ['local_date','time_slot','status'])
        csv_file(dest/'calendar.csv', schedule)
        all_events.extend(exceptions)
        outages.extend(quality(dest, full))
        print(part, counts(full))
    # Commit only one digest for the entire independent log table, not holdout counts.
    columns = ('run_number rows raw_complete raw_partial raw_missed raw_interrupted '
               'speed_nonnull ci_nonnull weather_complete').split()
    observed = [{k: str(row[k]) for k in columns} for row in manifests]
    require(digest(json.dumps(observed, sort_keys=True).encode()) ==
            'd0c81977b09c92d49359b2076b5e208baff5e20ef7f771d5783a31f9000a765f',
            'runner log mismatch')
    report(out, manifests, all_events, outages)
    csv_file(out/'split_manifest.csv', calendar)
    csv_file(out/'snapshot_manifest.csv', manifests)
    as_json(out/'snapshot_manifest.json', manifests)
    as_json(out/'SHA256.json', checksums(out))


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    PACKAGE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT.parent) as tmp:
        stage = Path(tmp) / 'snapshot'
        snapshot(stage)
        pack = Path(tmp) / PACKAGE.name
        handoff(stage/'train', pack)
        if OUT.exists():
            require(checksums(OUT) == checksums(stage), 'Snapshot differs, use a new version')
        if PACKAGE.exists():
            require(PACKAGE.read_bytes() == pack.read_bytes(), 'Handoff differs, use a new version')
        if not OUT.exists():
            stage.rename(OUT)
        if not PACKAGE.exists():
            pack.rename(PACKAGE)
        print('snapshot digest', digest((OUT/'SHA256.json').read_bytes()))
        print('train package digest', digest(PACKAGE.read_bytes()))


if __name__ == '__main__':
    build()
