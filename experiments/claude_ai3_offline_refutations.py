"""AI3: offline RUP refutations for AH3's three unrefuted random UNSAT sources with different CDCL configurations.

Sources: W6 02188 random_250_1, 02189 random_250_2, 02235 rand5_50 (sha256 checked against AG1's ledger). Neither V89
nor any configuration has refuted them (AH3: V89 timeout at 600 s; z3 says UNSAT in 2-10 s, unchecked).
Configurations, each in its own process with a 1,200 s CPU cap (3 runs in parallel, 9 runs, about 1 h wall):
  v89_shuffle:s   V89 CDCL on a seeded variable renaming and clause / literal shuffle (seeds 0, 1) -- changes V89's
                  variable order and tie-breaking, which is its only configurable search policy
  v36             V36's CDCL (a different implementation: its own heuristic and restart policy), clauses as parsed
A refutation is mapped back to the original variables and checked by verify_certificate.check_rup (reference) and by
verifier/verify_rup_array (AG4) on the original clauses; the proof is saved gzip'd. Reported: per source and
configuration the result, discovery CPU, proof lines and both checkers' verdicts.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai3_offline_refutations W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AI3.
"""
import gzip
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ai3-offline-refutations')
IDS = ('02188', '02189', '02235')
CONFIGS = ('v89_shuffle:0', 'v89_shuffle:1', 'v36')


def child(path, sid, config):
    resource.setrlimit(resource.RLIMIT_CPU, (1200, 1201))
    sys.path.insert(0, 'verifier')
    from collections import Counter
    import verify_certificate as VC
    import verify_model as VM
    import verify_rup_array as RA
    cnf = [list(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    vs = sorted({abs(l) for c in cnf for l in c})
    if config.startswith('v89_shuffle'):
        import experiments.claude_v89_fast_cdcl as V89
        rng = random.Random(f'ai3:{sid}:{config}')
        perm = vs[:]
        rng.shuffle(perm)
        f = dict(zip(vs, perm))
        back = {b: a for a, b in f.items()}
        cl = [[(1 if l > 0 else -1) * f[abs(l)] for l in c] for c in cnf]
        rng.shuffle(cl)
        for c in cl:
            rng.shuffle(c)
        t = time.process_time()
        st, out = V89.cdcl(cl, Counter())
        disc = time.process_time() - t
        if st == 'UNSAT':
            out = [[(1 if l > 0 else -1) * back[abs(l)] for l in ln] for ln in out]
    else:
        import experiments.claude_v36_cdcl_rup as V36
        t = time.process_time()
        st, out = V36.cdcl([list(c) for c in cnf], Counter())
        disc = time.process_time() - t
    r = dict(id=sid, config=config, result=st, discovery=round(disc, 2))
    if st == 'UNSAT':
        norm = VC.normalize(cnf)
        t = time.process_time(); ok1, why1 = VC.check_rup(norm, out); c1 = time.process_time() - t
        t = time.process_time(); ok2, why2, _ = RA.check_rup(norm, out); c2 = time.process_time() - t
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f'{sid}_{config.replace(":", "_")}.rup.gz').write_bytes(gzip.compress(''.join(' '.join(map(str, l)) + ' 0\n' for l in out).encode(), mtime=0))
        r.update(lines=len(out), ref=[ok1, why1], ref_check=round(c1, 2), arr=[ok2, why2], arr_check=round(c2, 2))
    print(json.dumps(r), flush=True)


def one(item):
    sid, path, config = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ai3_offline_refutations', 'child', path, sid, config], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(id=sid, config=config, result='timeout (1,200 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    items = []
    for i in IDS:
        p = Path(w6) / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256'], i
        items += [(i, str(p), c) for c in CONFIGS]
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, items)
    for r in rows:
        r['name'] = led[r['id']]['name']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(sys.argv[1])
