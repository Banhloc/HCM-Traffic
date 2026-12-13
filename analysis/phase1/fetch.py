"""Acquire the pinned production ZIPs via GitHub GET only."""
import csv
import hashlib
from pathlib import Path
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / 'data/snapshots/20261213_v1'
SOURCES = list(csv.DictReader((HERE / 'sources.csv').read_text().splitlines()))


def verified(row, path):
    if path.stat().st_size != int(row['bytes']):
        raise ValueError(f'Wrong size: {path}')
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != row['sha256']:
            raise ValueError(f'Digest mismatch: {path}')
    return path


def archive(row):
    return CACHE / (row['artifact_id'] + '.zip')


def download(row):
    path = archive(row)
    if path.exists():
        return verified(row, path)
    part = path.with_suffix('.part')
    api = 'repos/kienhuynh22/HCM-Traffic/actions/artifacts/' + row['artifact_id'] + '/zip'
    for attempt in range(4):
        try:
            with part.open('wb') as f:
                subprocess.run(['gh', 'api', api], stdout=f, check=True, timeout=360)
            verified(row, part).rename(path)
            print(row['date'], 'verified', flush=True)
            return path
        except (ValueError, subprocess.SubprocessError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


if __name__ == '__main__':
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, reversed(SOURCES)))
