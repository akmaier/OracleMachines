"""X163: an on-disk class-proof cache for cold workers (measured alternative to X157's in-process cache).

Worker (one cold process per query, RLIMIT_CPU = 10 s): load the cache directory (one JSON file per class, named by
sha256 of its canon_signed form, plus the stored pre-walk forms), run X157's cached query (X152 pipeline, transport of
cached classes, CDCL + trim of missing ones, oracle-cert-4 certificate verified by v4 on the query's bytes) and, only if
v4 accepted, write the newly solved class proofs to the cache. Load and store CPU are reported separately.
Stream: X157's frozen 48 queries (N1 / N2, k = 3, n = 24-48, base + 5 renamings), same order, a fresh empty cache.
Comparators (from X157's run, same stream): the in-process cache arm and v7k6 cold.
Corruption control: afterwards, one stored class proof (the largest class of N2 n = 32) has one literal flipped in a
middle line; the next renamed N2 n = 32 query must then be rejected by v4 (or decline), never accepted.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x163_disk_cache X157PANEL CACHEDIR
  python3 -m experiments.claude_x163_disk_cache one CNF CACHEDIR CERTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X163.
"""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

import experiments.claude_x157_class_cache_stream as X157

OUT = Path('experiments/results/x163-disk-cache')


def one(cnf_path, cache_dir, cert_dir):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    t0 = time.process_time()
    cd = Path(cache_dir)
    cd.mkdir(parents=True, exist_ok=True)
    pf = cd / 'pre_forms.json'
    cache = dict(pre_forms=set(json.loads(pf.read_text())) if pf.exists() else set(), classes={})
    for p in cd.glob('class_*.json'):
        e = json.loads(p.read_text())
        cache['classes'][e['form']] = e['entry']
    known = set(cache['classes'])
    t_load = time.process_time() - t0
    t1 = time.process_time()
    res, info = X157.cached_query(cnf_path, cache, cert_dir)
    t_query = time.process_time() - t1
    t2 = time.process_time()
    stored = 0
    if res == 'verified':
        for form, e in cache['classes'].items():
            if form not in known:
                (cd / f"class_{hashlib.sha256(form.encode()).hexdigest()}.json").write_text(json.dumps(dict(form=form, entry=e)))
                stored += 1
        pf.write_text(json.dumps(sorted(cache['pre_forms'])))
    t_store = time.process_time() - t2
    print(json.dumps(dict(final=res, cpu=round(time.process_time() - t0, 3), load=round(t_load, 3), query=round(t_query, 3),
                          store=round(t_store, 3), stored=stored, **info)))


def call(path, cache, certs):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x163_disk_cache', 'one', str(path), str(cache), str(certs)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    if ev:
        return ev[-1]
    return dict(final='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', cpu=10.0, stderr=pr.stderr[-200:])


def main(panel, cache):
    OUT.mkdir(parents=True, exist_ok=True)
    panel, cache = Path(panel), Path(cache)
    certs = cache.parent / 'x163_certs'
    certs.mkdir(parents=True, exist_ok=True)
    x157 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x157-class-cache-stream/run.jsonl')}
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for sid in x157:
            r = call(panel / 'src' / f'{sid}.cnf', cache, certs)
            row = dict(id=sid, n=x157[sid]['n'], position=x157[sid]['position'], disk=r, inproc=x157[sid]['cached'], cold=x157[sid]['cold'])
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=sid, disk=r, inproc=row['inproc']['result'], cold=row['cold']['result'])), flush=True)
    # corruption control
    import experiments.claude_x152_class_proof_transport as X152
    victim = None
    for p in sorted(cache.glob('class_*.json'), key=lambda p: -p.stat().st_size):
        victim = p
        break
    e = json.loads(victim.read_text())
    proof = e['entry']['proof']
    mid = len(proof) // 2
    line = next(i for i in range(mid, len(proof)) if proof[i])
    proof[line][0] = -proof[line][0]
    victim.write_text(json.dumps(e))
    tampered = []
    for sid in ('N2_k3_n32_t0', 'N1_k3_n32_t0', 'N2_k3_n40_t0', 'N2_k3_n24_t0', 'N1_k3_n24_t0'):
        r = call(panel / 'src' / f'{sid}.cnf', cache, certs)
        tampered.append(dict(id=sid, **r))
        print('tampered', sid, json.dumps(r), flush=True)
    ok = lambda r: r in ('verified', 'certified')
    s = dict(n=len(rows), disk=sum(ok(r['disk']['final']) for r in rows), inproc=sum(ok(r['inproc']['result']) for r in rows),
             cold=sum(ok(r['cold']['result']) for r in rows),
             disk_vs_inproc=dict(disk_only=[r['id'] for r in rows if ok(r['disk']['final']) and not ok(r['inproc']['result'])],
                                 inproc_only=[r['id'] for r in rows if ok(r['inproc']['result']) and not ok(r['disk']['final'])]),
             load_cpu_max=max(r['disk'].get('load', 0) for r in rows), store_cpu_max=max(r['disk'].get('store', 0) for r in rows),
             cpu_on_common=dict(disk=round(sum(r['disk']['cpu'] for r in rows if ok(r['disk']['final']) and ok(r['inproc']['result'])), 2),
                                inproc=round(sum(r['inproc']['cpu'] for r in rows if ok(r['disk']['final']) and ok(r['inproc']['result'])), 2)),
             cache_files=len(list(cache.glob('class_*.json'))), tampered_file=victim.name, tampered=tampered,
             tampered_accepted=sum(t['final'] == 'verified' and t.get('hits', 0) > 0 for t in tampered))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'tampered'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
