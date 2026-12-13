"""Run offline after building. Only compare keys, checksums and technical QA."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from audit import digest
from build import OUT, PACKAGE, PARTS, checksums
from fetch import ROOT, verified
from validate import DAYS, GAP, SMALL, GRID, read_csv, split
from verify_train import verify


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class Phase1(unittest.TestCase):
    def test_partition_boundary(self):
        self.assertEqual([split(d) for d in DAYS], ['train']*15 + ['validation']*6 + ['test']*4)
        for d in ['2026-11-18','2026-12-14']:
            with self.assertRaises(ValueError):
                split(d)

    def test_checksum_and_schema_fail_closed(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'fake.csv'
            path.write_bytes(b'wrong\n')
            with self.assertRaises(ValueError):
                verified({'bytes': '6', 'sha256': '0'*64}, path)
            with self.assertRaises(ValueError):
                read_csv(path, SMALL, digest(path.read_bytes()))

    def test_calendar_and_partition_grid(self):
        calendar = table(OUT / 'split_manifest.csv')
        self.assertEqual([r['local_date'] for r in calendar], DAYS)
        self.assertEqual([r['local_date'] for r in calendar if r['exported']=='0'], [GAP])
        seen = set()
        for part, rel in PARTS.items():
            rows = table(OUT / rel / 'observations_full.csv')
            dates = [d for d in DAYS if split(d)==part and d!=GAP]
            expected = {(d,t,s) for d in dates for t,s in GRID}
            self.assertEqual(len(rows), len(expected))
            self.assertTrue({(r['local_date'],r['time_slot'],r['segment_direction_id']) for r in rows}
                            == expected)
            ids = {r['observation_id'] for r in rows}
            self.assertEqual(len(ids), len(rows))
            self.assertFalse(seen & ids)
            seen.update(ids)
        self.assertEqual(len(seen), 11544)

    def test_release_hashes(self):
        hashes = checksums(OUT)
        hashes.pop('SHA256.json')
        self.assertEqual(hashes, json.loads((OUT/'SHA256.json').read_bytes()))

    def test_train_matches_original_if_present(self):
        old = ROOT/'deliverables/goi_B_pipeline_nghien_cuu/data'
        if not old.is_dir():
            self.skipTest('optional independent earlier handoff absent')
        for stem in ('observations','observations_full'):
            a = table(old / (stem + '_merged.csv'))
            b = table(OUT / 'train' / (stem + '.csv'))
            self.assertTrue({r['observation_id']: r for r in a} == {r['observation_id']: r for r in b})

    def test_zip_allowlist_and_holdout_rejection(self):
        with ZipFile(PACKAGE) as z:
            files = {name:z.read(name) for name in z.namelist()}
        self.assertEqual(set(files), {'observations.csv','observations_full.csv','daily_manifest.csv',
            'quality_by_route_day.csv','quality_codes.csv','missing_by_column.csv','slot_exceptions.csv',
            'calendar.csv','dictionary.tsv','TRAIN.md','routes.json','verify_train.py','SHA256.json'})
        verify(files)
        for name,data in files.items():
            if name.endswith('.csv'):
                self.assertEqual(data, (OUT/'train'/name).read_bytes())
        # Even if someone rebuilds the checksum file, a future date must fail.
        key = 'observations_full.csv'
        files[key] = files[key].replace(b'2026-11-19', b'2026-12-10', 1)
        hashes = json.loads(files['SHA256.json'])
        hashes[key] = digest(files[key])
        files['SHA256.json'] = json.dumps(hashes).encode()
        with self.assertRaisesRegex(ValueError, 'Train grid'):
            verify(files)


if __name__ == '__main__':
    unittest.main()
