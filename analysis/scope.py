"""Selection uses only pinned static geometry. Distances in metres."""
import hashlib
from itertools import combinations
import json
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import LineString

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CFG = json.loads((HERE/'study_scope.json').read_bytes())
BASE = ROOT/'data/processed'
OUT = BASE/CFG['version']
TRAIN = OUT/CFG['default_partition']
AUDIT = ROOT/'reports/phase1b'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def geometry():
    raw = (ROOT/'data/reference/candidates'/CFG['registry']/'paths.json').read_bytes()
    check(sha(raw) == CFG['registry_sha256'], 'registry digest')
    proj = Transformer.from_crs(4326, CFG['metric_crs'], always_xy=True)
    paths = {p['segment_id']+'__'+p['direction_id']:p for p in json.loads(raw)}
    lines = {k:LineString([proj.transform(*xy) for xy in p['geometry']['coordinates']])
             for k,p in paths.items()}
    check(len(paths)==13 and all(l.is_valid and l.length>0 for l in lines.values()), 'paths')
    return paths, lines


def select(lines):
    ids = sorted(lines)
    matrix = {a:{b:lines[a].distance(lines[b]) for b in ids} for a in ids}
    groups = {a:{a} for a in ids}
    tree = []
    for d,a,b in sorted((matrix[a][b],a,b) for a,b in combinations(ids,2)):
        if b in groups[a]:
            continue
        merged = groups[a] | groups[b]
        for k in merged:
            groups[k] = merged
        tree.append((d,a,b))
    gaps = [v[0]-u[0] for u,v in zip(tree,tree[1:])]
    check(gaps.count(max(gaps))==1, 'cut tie')
    cut = gaps.index(max(gaps))+1
    groups = {a:{a} for a in ids}
    for _,a,b in tree[:cut]:
        merged = groups[a] | groups[b]
        for k in merged:
            groups[k] = merged
    components = sorted(set(map(frozenset,groups.values())), key=len, reverse=True)
    check(len(components[0])>len(components[1]), 'component tie')
    return dict(**CFG, original=ids, selected=sorted(components[0]),
                excluded=sorted(set(ids)-components[0]), matrix_m=matrix,
                mst_m_from_to=tree, kept_edges=cut, gap_m=max(gaps),
                locked_at=(HERE/'locked_at.txt').read_text().strip())


if __name__=='__main__':
    result=select(geometry()[1])
    print(result['excluded'], result['gap_m'], result['mst_m_from_to'][-2:])
