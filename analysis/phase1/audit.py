"""Read only the pinned offline archives. Never open the collector's ledger."""
from collections import Counter
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tarfile
from tempfile import TemporaryDirectory
import zipfile

from fetch import archive, verified, CACHE, SOURCES

STUDY = 'hcm_urban_13paths'
REGISTRY = 'main13_20261117_869a0f5a'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def single(seq):
    item, = seq
    return item


def payload(z, basename):
    name = single(n for n in z.namelist() if n.split('/')[-1] == basename)
    data = z.read(name)
    require(digest(data) == z.read(name + '.sha256').decode().split()[0], basename)
    return data


def checkpoint(data):
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
        meta = json.load(tar.extractfile('checkpoint_manifest.json'))
        db = tar.extractfile('capture.sqlite').read()
    require(digest(db) == meta['sqlite_sha256'] and len(db) == meta['sqlite_size_bytes'],
            'SQLite checksum')
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'copy.sqlite'
        path.write_bytes(db)
        with closing(sqlite3.connect(path.as_uri() + '?immutable=1&mode=ro', uri=True)) as con:
            require(con.execute('pragma integrity_check').fetchall() == [('ok',)], 'SQLite integrity')
            counts = dict(con.execute('select provider, count(*) from attempts group by provider'))
            require(counts == meta['cumulative_counts'], 'Ledger counts')
    return dict(checkpoint_sha256=digest(data), sqlite_sha256=digest(db),
                sqlite_integrity='ok', checkpoint_utc=meta['created_at_utc'],
                cumulative_traffic=counts['traffic'], cumulative_weather=counts['weather'])


def inspect(row):
    day = row['date']
    with zipfile.ZipFile(verified(row, archive(row))) as z:
        info = checkpoint(payload(z, 'state_checkpoint.tar.gz'))
        bundle = payload(z, f"hcm_traffic_afternoon_37slots_{day}_run{row['run_id']}_attempt1.tar.gz")
    info['bundle_sha256'] = digest(bundle)
    captured = {}
    with tarfile.open(fileobj=io.BytesIO(bundle), mode='r:gz') as tar:
        first = tar.next()
        require(first.name == 'archive_manifest.json', 'archive manifest')
        manifest = json.load(tar.extractfile(first))
        for k, v in dict(study_id=STUDY, registry_version=REGISTRY, date=day, run_id=row['run_id'],
                         mode='afternoon_37slots', git_sha=row['commit'], run_attempt='1').items():
            require(str(manifest[k]) == v, (day, k, manifest[k]))
        files = manifest['files']
        require(len(files) == manifest['total_files'], 'manifest count')
        while (member := tar.next()) is not None:
            name = member.name
            entry = files.pop(name)
            require(member.isfile() and member.size == entry['size_bytes'], name)
            data = tar.extractfile(member).read()
            require(digest(data) == entry['sha256'], name)
            if name in ('publication/observations.csv', 'publication/observations_full.csv') or (
                    name.startswith(f'raw/{STUDY}/{day}/inventory_') and name.endswith('.json')):
                captured[name] = data
        require(not files, 'archive incomplete')
    info['verified_members'] = manifest['total_files']
    small, full = [captured.pop('publication/' + n + '.csv') for n in ('observations', 'observations_full')]
    inventory = json.loads(single(captured.values()))
    require(inventory['collection_kind'] == 'scheduled' and not inventory['interrupted'], day)
    snaps = inventory['snapshots']
    counts = Counter(s['status'] for s in snaps)
    for status in ('complete', 'partial', 'missed', 'interrupted'):
        info['raw_' + status] = counts[status]
    require(len(snaps) == 37 and sum(counts[s] for s in ('complete', 'partial', 'missed')) == 37, day)
    info.update(small_sha256=digest(small), full_sha256=digest(full))
    return info, small, full, snaps


def folder(row):
    return CACHE / 'checked' / row['artifact_id']


def audit(row):
    info, small, full, snaps = inspect(row)
    slots = [dict(scheduled_at=s['scheduled_at'], status=s['status'],
                  snapshot_id=Path(s['snapshot']).name if s.get('snapshot') else s.get('snapshot_id'))
             for s in snaps]
    out = folder(row)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'observations.csv').write_bytes(small)
    (out / 'observations_full.csv').write_bytes(full)
    proof = dict(source=row, checks=info, slots=slots)
    (out / 'audit.json').write_bytes(json.dumps(proof, sort_keys=True, indent=2).encode())
    print(row['date'], 'audit OK', flush=True)


if __name__ == '__main__':
    for source in SOURCES:
        audit(source)
