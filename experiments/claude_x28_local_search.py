"""X28: local search for the unstructured SAT residual.

Sources: X3's 26 SAT sources left open by every arm (X3's prepared
directory) and X21's 16 'unstructured SAT' residual sources (W6's prepared
directory). Arms, each ONE cold process (RLIMIT_CPU = 10 s; the model check
on the original bytes inside):
  walksat       WalkSAT with noise 0.5 (pick an unsatisfied clause at
                random; with probability 0.5 flip a random literal of it,
                else the literal with the fewest breaks), restarts every
                100 * n flips, seed = crc32 of the source id
  cdcl+walksat  V89 CDCL for a 1 s slice, then walksat for the rest
Reported per source: certified, flips, CPU; newly covered against X3 / X21.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x28_local_search run X3DIR W6DIR [JOBS]
  python3 -m experiments.claude_x28_local_search one ARM CNF OUTDIR NAME SEED   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X28.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time
import zlib

OUT = Path('experiments/results/x28-local-search')
ARMS = ('walksat', 'cdcl+walksat')


def walksat(cnf, rng, stats):
    vs = sorted({abs(l) for c in cnf for l in c})
    n = len(vs)
    occ = {v: [] for v in vs}
    for i, c in enumerate(cnf):
        for l in c:
            occ[abs(l)].append(i)
    while True:
        val = {v: rng.random() < 0.5 for v in vs}
        ntrue = [sum(val[abs(l)] == (l > 0) for l in c) for c in cnf]
        unsat = {i for i, t in enumerate(ntrue) if t == 0}
        pos = list(unsat)
        idx = {i: k for k, i in enumerate(pos)}

        def drop(i):
            k = idx.pop(i)
            last = pos.pop()
            if last != i:
                pos[k] = last
                idx[last] = k

        def add(i):
            idx[i] = len(pos)
            pos.append(i)
        for _ in range(100 * n):
            if not pos:
                return val
            c = cnf[pos[rng.randrange(len(pos))]]
            if rng.random() < 0.5:
                v = abs(c[rng.randrange(len(c))])
            else:
                best, v = None, None
                for l in c:
                    w = abs(l)
                    br = sum(1 for j in occ[w] if ntrue[j] == 1 and any(abs(x) == w and val[w] == (x > 0) for x in cnf[j]))
                    if best is None or br < best:
                        best, v = br, w
            val[v] = not val[v]
            stats['flips'] += 1
            for j in occ[v]:
                lit_true = any(abs(x) == v and val[v] == (x > 0) for x in cnf[j])
                before = ntrue[j]
                ntrue[j] += 1 if lit_true else -1
                if before == 0:
                    drop(j)
                elif ntrue[j] == 0:
                    add(j)
        stats['restarts'] += 1


def worker(arm, cnf_path, outdir, name, seed):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    stats = Counter()
    model = None
    if arm == 'cdcl+walksat':
        import experiments.claude_v89_fast_cdcl as V89
        import experiments.claude_v93_cdcl_slice as V93
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 1.0)
        except (V93.Slice, TimeoutError):
            r = None
        if r and r[0] == 'SAT':
            model, stats['by_cdcl'] = r[1], 1
        elif r and r[0] == 'UNSAT':
            print(json.dumps(dict(result='wrong', cpu=round(time.process_time(), 3))), flush=True)
            return
    print(json.dumps(dict(stage='search', cpu=round(time.process_time(), 3))), flush=True)
    if model is None:
        model = walksat(cnf, random.Random(int(seed)), stats)
    p = Path(outdir) / f'{name}.model.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    print(json.dumps(dict(result='certified' if ok else 'invalid', reason=why, flips=stats['flips'],
                          restarts=stats['restarts'], by_cdcl=stats['by_cdcl'], cpu=round(time.process_time(), 3))), flush=True)


def sources(x3dir, w6dir):
    out = []
    x3 = [json.loads(l) for l in open('experiments/results/x3-sat-structure/run.jsonl')]
    by = {}
    for r in x3:
        by.setdefault(r['id'], []).append(r)
    for sid, rs in by.items():
        if not any(r['result'] == 'certified' for r in rs):
            out.append(dict(origin='x3', id=sid, name=rs[0]['name'], path=str(Path(x3dir) / 'src' / f'{sid}.cnf')))
    x21 = json.loads(Path('experiments/results/x21-open-census/run.json').read_text())['rows']
    for r in x21:
        if r['truth'] is True and r['label'].startswith('open'):
            out.append(dict(origin='x21', id=r['id'], name=r['name'], path=str(Path(w6dir) / 'src' / f'{r["id"]}.cnf')))
    return out


def attempt(src, arm, d):
    seed = zlib.crc32(f'x28:{src["origin"]}:{src["id"]}'.encode())
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x28_local_search', 'one', arm, src['path'],
                         str(d), f'{src["origin"]}_{src["id"]}_{arm.replace("+", "_")}', str(seed)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'result' in e), None)
    row = dict(src, arm=arm, seed=seed, wall=round(time.time() - t0, 2))
    row.update(fin if fin else dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', cpu=10.0,
                                    stderr=None if pr.returncode in (-24, -9) else pr.stderr[-300:]))
    return row


def run(x3dir, w6dir, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'models'
    d.mkdir(exist_ok=True)
    srcs = sources(x3dir, w6dir)
    with ThreadPoolExecutor(jobs) as ex:
        rows = list(ex.map(lambda t: attempt(*t, d), [(s, a) for s in srcs for a in ARMS]))
    for r in rows:
        print(json.dumps({k: r.get(k) for k in ('origin', 'name', 'arm', 'result', 'flips', 'cpu')}), flush=True)
    s = {}
    for o in ('x3', 'x21'):
        for a in ARMS:
            g = [r for r in rows if r['origin'] == o and r['arm'] == a]
            s[f'{o}|{a}'] = dict(n=len(g), certified=sum(r['result'] == 'certified' for r in g),
                                 invalid=sum(r['result'] == 'invalid' for r in g), wrong=sum(r['result'] == 'wrong' for r in g))
    s['union_new'] = sum(any(r['result'] == 'certified' for r in rows if r['id'] == x['id'] and r['origin'] == x['origin']) for x in srcs)
    s['sources'] = len(srcs)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:7])
    else:
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
