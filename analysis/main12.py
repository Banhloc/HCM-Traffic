"""Rebuild from Phase 1 only. No collector or legacy main12 inputs."""
import csv
import json
import sys
from itertools import product
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from scope import HERE, ROOT, CFG, OUT, TRAIN, BASE, AUDIT, check, sha, geometry, select

sys.path.append(str(HERE/'phase1'))
from build import PARTS, STATIC, as_json, checksums, csv_file, quality
from validate import DAYS, GAP, SLOTS, FULL, SMALL, counts, split

SRC = BASE/CFG['source']
KEY = 'segment_direction_id'
EXCLUDED = 'P_0f0190d731b07ef2__B_TO_A'
FLAGS = ['observation_id','local_date','time_slot',KEY,'quality_reason_codes','technical_status',
         'ci_ready','model_ready','needs_review','ci_status','model_status','closure_status',
         'target_valid_coverage','absolute_speed_coverage']
PACK = {k:f'phase1_{k}_main12_train_20261213_v1.zip' for k in 'AB'}


def read(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def verify_source():
    raw = (SRC/'SHA256.json').read_bytes()
    check(sha(raw)==CFG['source_manifest_sha256'], 'source manifest')
    actual = checksums(SRC)
    actual.pop('SHA256.json')
    check(actual==json.loads(raw), 'source changed')


def block(rows, fields):
    return [{k:r[k] for k in fields} for r in rows]


def stats(rows):
    c = counts(rows)
    n = len(rows)
    ids = {r['observation_id'] for r in rows}
    keys = {(r['local_date'],r['time_slot'],r[KEY]) for r in rows}
    return dict(**c, unique_ids=len(ids), unique_keys=len(keys), duplicates=n-len(keys),
                speed_missing=n-c['speed_nonnull'], ci_missing=n-c['ci_nonnull'],
                weather_missing=n-c['weather_complete'], incomplete_any=n-c['all_three_complete'],
                ci_valid_model_false=sum(bool(r['ci']) and r['model_ready']=='false' for r in rows))


def compare(rows, part, version, routes):
    calendar = [d for d in DAYS if part=='all' or split(d)==part]
    expected = set(product(set(calendar)-{GAP}, SLOTS, routes))
    actual = {(r['local_date'],r['time_slot'],r[KEY]) for r in rows}
    c = stats(rows)
    check(actual==expected and len(actual)==len(rows)==c['unique_ids'], (part,version))
    total = len(calendar)*37*len(routes)
    return dict(version=version, split=part, **c, calendar_keys=total,
                missing_calendar=total-len(actual), missing_capture_days=len(expected-actual))


def generate(dest, audit):
    paths, lines = geometry()
    decision = select(lines)
    check(decision['excluded']==[EXCLUDED] and len(decision['selected'])==12, 'scope mismatch')
    audit.mkdir()
    as_json(audit/'scope_manifest.json',decision)
    ids = decision['selected']
    csv_file(audit/'distance_matrix_m.csv', [dict(route=k,**v) for k,v in decision['matrix_m'].items()])
    csv_file(audit/'mst.csv',[dict(distance_m=d,left=a,right=b,kept=i<decision['kept_edges'])
                              for i,(d,a,b) in enumerate(decision['mst_m_from_to'])])
    verify_source()
    dest.mkdir()
    as_json(dest/'registry.json',[paths[k] for k in ids])
    old, new, calendar, daily, comparison = [], [], [], [], []
    for part,rel in PARTS.items():
        src, out = SRC/rel, dest/rel
        out.mkdir(parents=True)
        full = read(src/'observations_full.csv')
        kept = [r for r in full if r[KEY] in ids]
        keys = {r['observation_id'] for r in kept}
        small = [r for r in read(src/'observations.csv') if r['observation_id'] in keys]
        check(len(small)==len(kept) and {r['observation_id']:r for r in small} ==
              {r['observation_id']:r for r in block(kept,SMALL)},'common columns')
        before = compare(full, part, CFG['source'], decision['original'])
        after = compare(kept, part, CFG['version'], ids)
        comparison.extend([before,after])
        csv_file(out/'observations.csv',small,SMALL)
        csv_file(out/'observations_full.csv',kept,FULL)
        csv_file(out/'quality_flags.csv',block(kept,FLAGS))
        csv_file(out/'summary.csv',[after])
        quality(out,kept)
        dates = [dict(r,expected=444,exported=0 if r['local_date']==GAP else 444)
                 for r in read(src/'calendar.csv')]
        calendar.extend(dates)
        csv_file(out/'calendar.csv',dates)
        grid = [dict(local_date=r['local_date'],time_slot=t,segment_direction_id=k,
                     calendar_status=r['status']) for r in dates for t,k in product(SLOTS,ids)]
        csv_file(out/'calendar_grid.csv',grid)
        exceptions = [dict(local_date=r['local_date'],time_slot=r['time_slot'],collector13_status=r['status'])
                      for r in read(src/'slot_exceptions.csv')]
        csv_file(out/'collector13_exceptions.csv',exceptions,['local_date','time_slot','collector13_status'])
        manifest = []
        for m in read(src/'daily_manifest.csv'):
            day = m['date']
            raw = {'collector13_'+k:v for k,v in m.items() if k.startswith('raw_')}
            manifest.append(dict(version=CFG['version'],date=day,split=part,source_run_id=m['run_id'],
                                 **raw,**stats([r for r in kept if r['local_date']==day])))
        daily.extend(manifest)
        csv_file(out/'daily_manifest.csv',manifest)
        old.extend(full)
        new.extend(kept)
    comparison.extend([compare(old,'all',CFG['source'],decision['original']),
                       compare(new,'all',CFG['version'],ids)])
    csv_file(audit/'comparison.csv',comparison)
    csv_file(dest/'split_manifest.csv',calendar)
    csv_file(dest/'snapshot_manifest.csv',daily)
    as_json(dest/'snapshot_manifest.json',daily)
    quality(dest,new)
    csv_file(dest/'summary.csv',[comparison[-1]])
    fields = [KEY,'segment_id','direction_id',*STATIC,'oneway']
    routes = {r[KEY]:r for r in block(read(dest/'train/observations_full.csv'),fields)}
    check(len({r['road_name'] for r in routes.values()})==8, 'road count')
    csv_file(dest/'routes.csv',[routes[k] for k in ids])
    as_json(dest/'SHA256.json',checksums(dest))
    print(comparison[-1])


def package(dest, role, path):
    common = ['observations.csv','summary.csv','calendar.csv','daily_manifest.csv',
              'collector13_exceptions.csv','quality_codes.csv','quality_by_route_day.csv']
    extra = ['observations_full.csv','quality_flags.csv','missing_by_column.csv','calendar_grid.csv']
    files = {name:(dest/'train'/name).read_bytes() for name in common+(extra if role=='B' else [])}
    files['routes.csv'] = (dest/'routes.csv').read_bytes()
    files['dictionary.tsv'] = (HERE/'phase1/dictionary.tsv').read_bytes().replace(b'\r\n',b'\n')
    for name,src in [('README.md',role+'.md'),('method.md','method.md'),('verify.py','verify.py')]:
        files[name] = (HERE/'handoff'/src).read_bytes().replace(b'\r\n',b'\n')
    if role == 'B':
        # Keep the original v1 README byte layout in the frozen archive.
        files['README.md'] = files['README.md'].rstrip(b'\n') + b'\n\n\n'
    files['SHA256.json'] = json.dumps({k:sha(v) for k,v in files.items()},sort_keys=True).encode()
    with ZipFile(path,'w') as z:
        for k,v in sorted(files.items()):
            item = ZipInfo(k)
            item.create_system = 0
            z.writestr(item,v,compress_type=ZIP_DEFLATED)


def publish():
    AUDIT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=BASE) as temp:
        tmp = type(BASE)(temp)
        generate(tmp/'data',tmp/'audit')
        targets = [(tmp/'data',OUT),(tmp/'audit',AUDIT/'selection')]
        for role,name in PACK.items():
            package(tmp/'data',role,tmp/name)
            targets.append((tmp/name, ROOT/'deliverables'/name))
        for a,b in targets:
            if b.exists():
                check(checksums(a)==checksums(b) if a.is_dir() else a.read_bytes()==b.read_bytes(), b)
        for a,b in targets:
            if not b.exists():
                a.rename(b)
    verify_source()


if __name__=='__main__':
    publish()
