"""X164: X163's on-disk class-proof cache with eager stores (each class proof written as soon as it is solved).

X163: cold workers with a disk cache certify 18 / 48 of X157's stream against 36 for X157's in-process cache, because
X163 stored proofs only after the query's certificate passed v4, so queries that timed out stored nothing. Here every
class proof is written to the cache directory the moment X157's query solves it (the dict that holds the cached
classes writes through), together with the forms seen so far. Soundness is unchanged: a stored proof is used only
inside a certificate that v4 verifies on the using query's bytes (X163's corruption control).
Worker: one cold process per query, RLIMIT_CPU = 10 s; stream: X157's 48 queries in order, empty cache at start.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x164_disk_cache_eager X157PANEL CACHEDIR
  python3 -m experiments.claude_x164_disk_cache_eager one CNF CACHEDIR CERTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X164.
"""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

import experiments.claude_x157_class_cache_stream as X157

OUT = Path('experiments/results/x164-disk-cache-eager')


class WriteThrough(dict):
    def __init__(self, cd, pre):
        super().__init__()
        self.cd, self.pre = cd, pre
        self.stored = 0

    def store(self, form, entry):
        super().__setitem__(form, entry)

    def __setitem__(self, form, entry):
        super().__setitem__(form, entry)
        tmp = self.cd / f'.tmp_{hashlib.sha256(form.encode()).hexdigest()}'
        tmp.write_text(json.dumps(dict(form=form, entry=entry)))
        tmp.rename(self.cd / f"class_{hashlib.sha256(form.encode()).hexdigest()}.json")
        (self.cd / 'pre_forms.json').write_text(json.dumps(sorted(self.pre)))
        self.stored += 1


def one(cnf_path, cache_dir, cert_dir):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    t0 = time.process_time()
    cd = Path(cache_dir)
    cd.mkdir(parents=True, exist_ok=True)
    pf = cd / 'pre_forms.json'
    pre = set(json.loads(pf.read_text())) if pf.exists() else set()
    classes = WriteThrough(cd, pre)
    for p in cd.glob('class_*.json'):
        e = json.loads(p.read_text())
        classes.store(e['form'], e['entry'])
    cache = dict(pre_forms=pre, classes=classes)
    t_load = time.process_time() - t0
    res, info = X157.cached_query(cnf_path, cache, cert_dir)
    print(json.dumps(dict(final=res, cpu=round(time.process_time() - t0, 3), load=round(t_load, 3), stored=classes.stored, **info)))


def call(path, cache, certs):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x164_disk_cache_eager', 'one', str(path), str(cache), str(certs)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    if ev:
        return ev[-1]
    return dict(final='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', cpu=10.0)


def main(panel, cache):
    OUT.mkdir(parents=True, exist_ok=True)
    panel, cache = Path(panel), Path(cache)
    certs = cache.parent / 'x164_certs'
    certs.mkdir(parents=True, exist_ok=True)
    x157 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x157-class-cache-stream/run.jsonl')}
    x163 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x163-disk-cache/run.jsonl')}
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for sid in x157:
            before = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
            r = call(panel / 'src' / f'{sid}.cnf', cache, certs)
            after = len(list(cache.glob('class_*.json')))
            row = dict(id=sid, n=x157[sid]['n'], position=x157[sid]['position'], eager=dict(r, files_added=after - before),
                       x163=x163[sid]['disk']['final'], inproc=x157[sid]['cached']['result'], cold=x157[sid]['cold']['result'])
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=sid, eager=row['eager'], x163=row['x163'], inproc=row['inproc'], cold=row['cold'])), flush=True)
    ok = lambda v: v in ('verified', 'certified')
    s = dict(n=len(rows), eager=sum(ok(r['eager']['final']) for r in rows), x163_after_verify=sum(ok(r['x163']) for r in rows),
             x157_inproc=sum(ok(r['inproc']) for r in rows), v7k6_cold=sum(ok(r['cold']) for r in rows),
             eager_vs_inproc=dict(eager_only=[r['id'] for r in rows if ok(r['eager']['final']) and not ok(r['inproc'])],
                                  inproc_only=[r['id'] for r in rows if ok(r['inproc']) and not ok(r['eager']['final'])]),
             union_eager_cold=sum(ok(r['eager']['final']) or ok(r['cold']) for r in rows),
             by_n={n: dict(eager=sum(ok(r['eager']['final']) for r in rows if r['n'] == n), inproc=sum(ok(r['inproc']) for r in rows if r['n'] == n),
                           cold=sum(ok(r['cold']) for r in rows if r['n'] == n)) for n in (24, 32, 40, 48)},
             rejected=sum(r['eager']['final'] == 'rejected' for r in rows), cache_files=len(list(cache.glob('class_*.json'))))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
