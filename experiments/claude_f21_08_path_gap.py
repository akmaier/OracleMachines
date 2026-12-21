"""F21-08: D21-13's path-count gap for E21-10. For the priority-one objects (rows V20-01 / 15 / 19 / 22) D21-13 counted
680 path occurrences (n_paths) but listed at most five paths per object, 658 in all. The 22 unlisted occurrences are
classified with the available inventory only:
  duplicates      a path listed twice within or across objects (checked over all listed paths);
  omitted names   occurrences beyond the listing cap: recovered by hashing every current file of D21-13's patterns in the
                  priority-one scratch directories whose path is NOT listed, and keeping those whose full sha256 equals one
                  of the truncated objects (identity by digest only, never by size or name);
  missing files   n_paths - listed - recovered for an object (occurrences that no current file accounts for).
Run from the repository root: python3 -m experiments.claude_f21_08_path_gap SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task F21-08.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE = Path('experiments/results/d21-13-v20-retention')
OUT = Path('experiments/results/f21-08-path-gap')
P1 = {'V20-01', 'V20-15', 'V20-19', 'V20-22'}
PATS = ('*.cert.json', '*.model.json', '*.rup', '*.drup', '*.cases.jsonl', '*.lines.jsonl', '*.drat', '*.cnf')


def digest(p):
    h = sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main(scratch):
    S = Path(scratch)
    objs = [o for o in json.loads((BASE / 'objects.json').read_text()) if set(o['rows']) & P1]
    run = json.loads((BASE / 'run.json').read_text())
    dirs = sorted({d for r in run['rows'] if r['row'] in P1 for d in r['dirs']})
    listed = [p for o in objs for p in o['paths']]
    dup = [p for p, n in Counter(listed).items() if n > 1]
    trunc = {o['sha256']: o for o in objs if o['n_paths'] > len(o['paths'])}
    found = defaultdict(list)
    scanned = 0
    ls = set(listed)
    for d in dirs:
        for pat in PATS:
            for f in (S / d).rglob(pat):
                if not f.is_file() or f.is_symlink():
                    continue
                rel = str(f.relative_to(S))
                if rel in ls:
                    continue
                scanned += 1
                h = digest(f)
                if h in trunc:
                    found[h].append(rel)
    rows = []
    for h, o in trunc.items():
        unl = o['n_paths'] - len(o['paths'])
        rec = sorted(set(found[h]))
        rows.append(dict(sha256=h, kind=o['kind'], n_paths=o['n_paths'], listed=len(o['paths']), unlisted=unl, recovered=len(rec),
                         missing=max(0, unl - len(rec)), extra=max(0, len(rec) - unl), recovered_paths=rec))
    summ = dict(objects=len(objs), occurrences=sum(o['n_paths'] for o in objs), listed=len(listed), gap=sum(o['n_paths'] for o in objs) - len(listed),
                duplicate_listed_paths=dup, truncated_objects=len(rows), omitted_names_recovered=sum(r['recovered'] for r in rows),
                missing_files=sum(r['missing'] for r in rows), unexpected_extra=sum(r['extra'] for r in rows), files_scanned_unlisted=scanned,
                dirs=dirs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, objects=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for r in rows:
        print(r['sha256'][:12], r['kind'], r['n_paths'], r['listed'], r['unlisted'], r['recovered'], r['missing'], r['recovered_paths'][:3])


if __name__ == '__main__':
    main(*sys.argv[1:])
