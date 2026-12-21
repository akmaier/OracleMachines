"""E21-10: the priority-one V20 files (union artifacts with load-dependent outcomes: V20-01, V20-15, V20-19, V20-22) re-hashed
and compared with D21-13's baseline (experiments/results/d21-13-v20-retention/objects.json: full sha256 per object, with
every path it was seen at). Read-only on scratch; large logs stay local.
Per baseline path of a priority-one object (D21-13 listed at most five paths per object; objects seen at more
paths are reported, their unlisted paths cannot be compared): present now, same size, same sha256 (a size match alone is not accepted).
Objects are counted once (shared files: one digest seen under several paths or rows) and per row separately.
Same-size control: a temporary copy of one priority-one file with one byte changed (size unchanged) must be detected by
the digest comparison and not by the size comparison; the copy is deleted afterwards.
Losses: baseline paths now absent or changed. Duplicate locations: D21-13's tracked duplicates, re-verified by hashing the
tracked copy (raw, gunzipped or tar member) now.
Run from the repository root: python3 -m experiments.claude_e21_10_priority_recheck SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task E21-10.
"""
from collections import defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile

BASE = Path('experiments/results/d21-13-v20-retention/objects.json')
OUT = Path('experiments/results/e21-10-priority-recheck')
P1 = {'V20-01', 'V20-15', 'V20-19', 'V20-22'}


def digest(p):
    h = sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def tracked_bytes(loc):
    if '!' in loc:
        arc, mem = loc.split('!', 1)
        with tarfile.open(arc) as tf:
            return tf.extractfile(mem).read()
    if loc.endswith(' (gunzip)'):
        return gzip.decompress(Path(loc[:-len(' (gunzip)')]).read_bytes())
    return Path(loc).read_bytes()


def main(scratch):
    S = Path(scratch)
    objs = [o for o in json.loads(BASE.read_text()) if set(o['rows']) & P1]
    paths, unlisted = [], []
    for o in objs:
        if o['n_paths'] > len(o['paths']):
            unlisted.append(dict(sha256=o['sha256'][:16], listed=len(o['paths']), seen=o['n_paths']))
        for p in o['paths']:
            f = S / p
            now = dict(present=f.is_file())
            if now['present']:
                now.update(size=f.stat().st_size, sha256=digest(f))
            paths.append(dict(path=p, sha256=o['sha256'], size=o['size'], kind=o['kind'], rows=o['rows'], same_size=now.get('size') == o['size'],
                              same_digest=now.get('sha256') == o['sha256'], present=now['present']))
    lost = [x for x in paths if not x['present']]
    changed = [x for x in paths if x['present'] and not x['same_digest']]
    per_row = defaultdict(lambda: dict(objects=0, witnesses=0, paths=0, unchanged_paths=0))
    for o in objs:
        for r in set(o['rows']) & P1:
            per_row[r]['objects'] += 1
            per_row[r]['witnesses'] += o['kind'] == 'witness'
    for x in paths:
        for r in set(x['rows']) & P1:
            per_row[r]['paths'] += 1
            per_row[r]['unchanged_paths'] += x['same_digest']
    shared = [dict(sha256=o['sha256'][:16], rows=o['rows'], n_paths=o['n_paths']) for o in objs if o['n_paths'] > 1 or len(set(o['rows']) & P1) > 1]
    dups = []
    for o in objs:
        if o['tracked_duplicate']:
            b = tracked_bytes(o['tracked_duplicate'])
            dups.append(dict(sha256=o['sha256'][:16], tracked=o['tracked_duplicate'], verified_now=sha256(b).hexdigest() == o['sha256']))
    # same-size control
    src = next(S / x['path'] for x in paths if x['present'] and x['kind'] == 'witness' and x['size'] > 100)
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / 'control'
        b = bytearray(src.read_bytes())
        b[len(b) // 2] = (b[len(b) // 2] + 1) % 256
        c.write_bytes(bytes(b))
        base = next(x for x in paths if S / x['path'] == src)
        control = dict(file=base['path'], size_detects=c.stat().st_size != base['size'], digest_detects=digest(c) != base['sha256'])
    out = dict(baseline=str(BASE), objects=len(objs), witnesses=sum(o['kind'] == 'witness' for o in objs), paths=len(paths),
               unchanged=sum(x['same_digest'] for x in paths), lost=lost, changed=changed, per_row=dict(per_row), shared_objects=shared,
               tracked_duplicates=dups, same_size_control=control,
               baseline_paths_not_listed=unlisted)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'shared_objects'}, indent=1), len(shared), 'shared objects')


if __name__ == '__main__':
    main(*sys.argv[1:])
