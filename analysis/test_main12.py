import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile
from handoff.verify import verify
import main12 as m


class Main12(unittest.TestCase):
    def test_source(self):
        m.verify_source()

    def test_selection(self):
        _,lines = m.geometry()
        result = m.select(dict(reversed(list(lines.items()))))
        saved = json.loads((m.AUDIT/'selection/scope_manifest.json').read_bytes())
        self.assertEqual(json.loads(json.dumps(result)),saved)
        self.assertEqual(result['excluded'],[m.EXCLUDED])
        self.assertEqual(len(result['selected']),12)
        self.assertAlmostEqual(result['gap_m'],7525.96659,places=2)

    def test_scope(self):
        for p in m.OUT.rglob('*'):
            if p.is_file():
                data=p.read_text(encoding='utf-8-sig')
                for term in (m.EXCLUDED.split('__')[0],'Lê Quý Đôn'):
                    self.assertNotIn(term,data,p)
        self.assertEqual(len(json.loads((m.OUT/'registry.json').read_bytes())),12)
        self.assertEqual(len({r['road_name'] for r in m.read(m.OUT/'routes.csv')}),8)

    def test_unchanged_and_split(self):
        for (part,rel),size in zip(m.PARTS.items(),[6216,2664,1776],strict=True):
            rows=m.read(m.SRC/rel/'observations_full.csv')
            kept=[r for r in rows if r[m.KEY]!=m.EXCLUDED]
            self.assertTrue(kept==m.read(m.OUT/rel/'observations_full.csv'))
            ids={r['observation_id'] for r in kept}
            self.assertEqual(len(ids),size)
            self.assertTrue(all(m.split(r['local_date'])==part for r in kept))
            small=[r for r in m.read(m.SRC/rel/'observations.csv') if r['observation_id'] in ids]
            self.assertTrue(small==m.read(m.OUT/rel/'observations.csv'))

    def test_calendar(self):
        grid=[r for rel in m.PARTS.values() for r in m.read(m.OUT/rel/'calendar_grid.csv')]
        keys={(r['local_date'],r['time_slot'],r[m.KEY]) for r in grid}
        self.assertEqual(len(keys),11100)
        self.assertEqual(len(grid),11100)
        self.assertEqual({r['local_date'] for r in grid if r['calendar_status']=='missing_day'},{m.GAP})

    def test_packages(self):
        for role,name in m.PACK.items():
            with ZipFile(m.ROOT/'deliverables'/name) as z:
                files={k:z.read(k) for k in z.namelist()}
                self.assertEqual(len(files),len(z.namelist()))
            verify(files)
            self.assertEqual('observations_full.csv' in files,role=='B')
            for k,v in files.items():
                self.assertNotIn(m.EXCLUDED.split('__')[0].encode(),v)
                self.assertNotIn('Lê Quý Đôn'.encode(),v)
                if k.endswith('.csv'):
                    expected=m.OUT if k=='routes.csv' else m.TRAIN
                    self.assertTrue(v==(expected/k).read_bytes())
                else:
                    self.assertIn(k,['README.md','method.md','verify.py','dictionary.tsv','SHA256.json'])

    def test_rebuild(self):
        with TemporaryDirectory() as td:
            base=Path(td)
            m.generate(base/'data',base/'audit')
            self.assertEqual(m.checksums(base/'data'),m.checksums(m.OUT))
            self.assertEqual(m.checksums(base/'audit'),m.checksums(m.AUDIT/'selection'))
            for k,name in m.PACK.items():
                m.package(base/'data',k,base/name)
                self.assertTrue((base/name).read_bytes()==(m.ROOT/'deliverables'/name).read_bytes())
        m.verify_source()


if __name__=='__main__':
    unittest.main()
