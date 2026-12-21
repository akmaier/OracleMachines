"""D21-13: D20-11's V20 retention risks checked against what exists now (read-only; nothing is copied or committed except
this summary).
For every scratch directory D20-11's inventory lists (row -> SCRATCH/<dir>), now: present or not, apparent bytes, and
every witness object (D20-11's patterns: *.cert.json, *.model.json, *.rup, *.drup, *.cases.jsonl, *.lines.jsonl, *.drat)
plus the sources beside them (*.cnf), each with exact sha256, size and path. Unique objects = distinct digests.
Tracked duplicates: claude_d21_05_y2018_deposit.tracked_digests (raw tracked files, gunzipped *.gz, *.tar.gz members).
Verifier revision: D20-11's per-row verifier list, re-read with the commit that last changed each verifier now.
Priority (D20-11's order): 1 union artifacts with load-dependent outcomes (V20-01, V20-15, V20-19, V20-22); 2 z3 DRAT
logs (v2003: V20-03 / V20-24); 3 the Golomb tree (u1905, deterministic, expensive). A priority object that D20-11 saw
and that is gone now (directory absent, or fewer witness files) is a priority loss. Large logs stay local.
Run from the repository root: python3 -m experiments.claude_d21_13_v20_retention SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task D21-13.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

INV = Path('experiments/results/d20-11-v20-inventory/inventory.json')
OUT = Path('experiments/results/d21-13-v20-retention')
PATS = ('*.cert.json', '*.model.json', '*.rup', '*.drup', '*.cases.jsonl', '*.lines.jsonl', '*.drat', '*.cnf')
PRIORITY = {'V20-01': 1, 'V20-15': 1, 'V20-19': 1, 'V20-22': 1, 'V20-03': 2, 'V20-24': 2, 'V20-02': 3, 'V20-10': 3}


def digest(p):
    h = sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main(scratch):
    import experiments.claude_d21_05_y2018_deposit as D05
    S = Path(scratch)
    inv = json.loads(INV.read_text())
    objs = {}                                     # digest -> dict(size, paths, rows, kind)
    dirs = {}
    for r in inv:
        for d, info in (r.get('scratch') or {}).items():
            e = dirs.setdefault(d, dict(rows=[], then=info, now=None))
            e['rows'].append(r['row'])
    for d, e in dirs.items():
        p = S / d
        if not p.is_dir():
            e['now'] = dict(present=False)
            continue
        files = sorted({f for pat in PATS for f in p.rglob(pat) if f.is_file() and not f.is_symlink()})
        wit = [f for f in files if not f.name.endswith('.cnf')]
        e['now'] = dict(present=True, witness_files=len(wit), source_files=len(files) - len(wit),
                        bytes=sum(f.stat().st_size for f in p.rglob('*') if f.is_file() and not f.is_symlink()))
        for f in files:
            h = digest(f)
            o = objs.setdefault(h, dict(size=f.stat().st_size, paths=[], rows=set(), kind='source' if f.name.endswith('.cnf') else 'witness'))
            o['paths'].append(str(f.relative_to(S)))
            o['rows'].update(e['rows'])
    tracked = D05.tracked_digests(set(objs))
    rev = lambda v: subprocess.run(['git', 'log', '-1', '--format=%h %cs', '--', v], capture_output=True, text=True).stdout.strip()
    rows = []
    for r in inv:
        ds = list((r.get('scratch') or {}).keys())
        mine = {h: o for h, o in objs.items() if r['row'] in o['rows']}
        lost = []
        for d in ds:
            then, now = dirs[d]['then'], dirs[d]['now']
            if then.get('present') and (not now['present'] or now['witness_files'] < then.get('witness_files', 0)):
                lost.append(dict(dir=d, then_witness_files=then.get('witness_files'), now=now))
        rows.append(dict(row=r['row'], priority=PRIORITY.get(r['row']), dirs={d: dict(then=dirs[d]['then'], now=dirs[d]['now']) for d in ds},
                         unique_witnesses=sum(o['kind'] == 'witness' for o in mine.values()),
                         unique_sources=sum(o['kind'] == 'source' for o in mine.values()),
                         witness_bytes=sum(o['size'] for o in mine.values() if o['kind'] == 'witness'),
                         tracked_duplicates=sorted({tracked[h] for h in mine if h in tracked}),
                         verifiers={v: dict(d20_11=i.get('revision'), now=rev(v)) for v, i in (r.get('verifiers') or {}).items()},
                         losses=lost))
    o_list = [dict(sha256=h, size=o['size'], kind=o['kind'], rows=sorted(o['rows']), paths=o['paths'][:5], n_paths=len(o['paths']),
                   tracked_duplicate=tracked.get(h)) for h, o in sorted(objs.items())]
    by_p = defaultdict(lambda: dict(rows=[], unique_witnesses=0, witness_bytes=0, losses=0))
    for x in rows:
        if x['priority']:
            b = by_p[x['priority']]
            b['rows'].append(x['row'])
            b['unique_witnesses'] += x['unique_witnesses']
            b['witness_bytes'] += x['witness_bytes']
            b['losses'] += len(x['losses'])
    summ = dict(dirs=len(dirs), dirs_present=sum(e['now']['present'] for e in dirs.values()),
                dirs_absent=sorted(d for d, e in dirs.items() if not e['now']['present']),
                unique_objects=len(objs), unique_witnesses=sum(o['kind'] == 'witness' for o in objs.values()),
                witness_bytes=sum(o['size'] for o in objs.values() if o['kind'] == 'witness'),
                tracked_duplicates=sum(h in tracked for h in objs), priority=dict(by_p),
                priority_losses=[(x['row'], l['dir']) for x in rows if x['priority'] for l in x['losses']],
                all_losses=[(x['row'], l['dir']) for x in rows for l in x['losses']])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows, dirs=dirs), indent=1, default=sorted) + '\n')
    (OUT / 'objects.json').write_text(json.dumps(o_list, indent=0) + '\n')
    print(json.dumps(summ, indent=1, default=sorted))


if __name__ == '__main__':
    main(*sys.argv[1:])
