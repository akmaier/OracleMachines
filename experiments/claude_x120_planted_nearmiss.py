"""X120: planted 3-SAT near-misses as a growing family (SAT near-miss, after X109).

X109: X109's frozen probSAT and V89 CDCL both miss W6's planted / random threshold instances (sat_400_{0.5,1,2},
exact4_sat, random_sat_{120,198}), probSAT stalling at 9-56 unsatisfied clauses. Here a growing family is generated
and the gap recorded:
  family    planted 3-SAT at clause ratio 4.2: a hidden assignment drawn uniformly, then m = round(4.2 n) clauses of
            3 distinct variables with uniform signs, each kept only if the hidden assignment satisfies it (naive
            planting, so every instance is SAT; known to bias literal frequencies toward the hidden assignment)
  qhidden   added after the naive run (every naive instance solved by probSAT in <= 0.16 s, so no near-miss): balanced
            q-hidden planting (Jia, Moore and Strain 2005): a candidate clause with t true literals under the hidden
            assignment is kept with probability w_t / w_1, w = (0, 1, 0.6, 0.4) for t = 0..3; w_1 = w_2 + w_3 makes every
            literal's expected sign frequency independent of the hidden assignment, so local search gets no bias
  sizes     n = 50, 100, 200, 400, 800; 5 instances each per family, seeds 'x120:<n>:<i>' / 'x120q:<n>:<i>' (fresh)
  arms      X109's probSAT (unchanged parameters cb = 2.3, eps = 1, seeded 'x109:<id>' as in X109, here with the
            minimum number of unsatisfied clauses tracked exactly at every flip) and V89 CDCL; one cold process each,
            RLIMIT_CPU = 10 s; every model checked by verify_model on the bytes
  near-miss the minimum number of unsatisfied clauses probSAT reached when it found no model
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x120_planted_nearmiss WORKDIR
  python3 -m experiments.claude_x120_planted_nearmiss one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X120.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

import experiments.claude_x109_local_search as X109

OUT = Path('experiments/results/x120-planted-nearmiss')
NS, PER, RATIO = (50, 100, 200, 400, 800), 5, 4.2


W = (0.0, 1.0, 0.6, 0.4)


def planted(n, seed, q=False):
    rng = random.Random(seed)
    hidden = [None] + [rng.random() < 0.5 for _ in range(n)]
    cnf = []
    while len(cnf) < round(RATIO * n):
        vs = rng.sample(range(1, n + 1), 3)
        c = [v if rng.random() < 0.5 else -v for v in vs]
        t = sum(hidden[abs(l)] == (l > 0) for l in c)
        if (t > 0 and not q) or (q and rng.random() < W[t] / W[1]):
            cnf.append(c)
    return cnf


def probsat_min(cnf, rng, say):
    """X109.probsat's loop with the minimum number of unsatisfied clauses tracked; reported at every new minimum
    below 100 and every 200,000 flips."""
    nv =max(abs(l) for c in cnf for l in c)
    val = [False] + [rng.random() < 0.5 for _ in range(nv)]
    occ = [[] for _ in range(2 * nv + 2)]
    idx = lambda l: 2 * abs(l) + (l < 0)
    for ci, c in enumerate(cnf):
        for l in c:
            occ[idx(l)].append(ci)
    ntrue, crit, brk = [0] * len(cnf), [0] * len(cnf), [0] * (nv + 1)
    unsat, pos = [], [-1] * len(cnf)
    for ci, c in enumerate(cnf):
        t = [l for l in c if val[abs(l)] == (l > 0)]
        ntrue[ci] = len(t)
        if not t:
            pos[ci] = len(unsat)
            unsat.append(ci)
        elif len(t) == 1:
            crit[ci] = abs(t[0])
            brk[abs(t[0])] += 1
    table = [(X109.EPS + b) ** -X109.CB for b in range(64)]
    flips, best = 0, len(unsat)
    while unsat:
        ci = unsat[rng.randrange(len(unsat))]
        c = cnf[ci]
        ws = [table[brk[abs(l)]] if brk[abs(l)] < 64 else 0.0 for l in c]
        r = rng.random() * sum(ws)
        k = 0
        while k < len(c) - 1 and r >= ws[k]:
            r -= ws[k]
            k += 1
        v = abs(c[k])
        flips += 1
        val[v] = not val[v]
        now_true, now_false = (2 * v) if val[v] else (2 * v + 1), (2 * v + 1) if val[v] else (2 * v)
        for cj in occ[now_true]:
            ntrue[cj] += 1
            if ntrue[cj] == 1:
                j = pos[cj]
                last = unsat.pop()
                if last != cj:
                    unsat[j] = last
                    pos[last] = j
                pos[cj] = -1
                crit[cj] = v
                brk[v] += 1
            elif ntrue[cj] == 2:
                brk[crit[cj]] -= 1
        for cj in occ[now_false]:
            ntrue[cj] -= 1
            if ntrue[cj] == 0:
                pos[cj] = len(unsat)
                unsat.append(cj)
                brk[v] -= 1
            elif ntrue[cj] == 1:
                w = next(abs(l) for l in cnf[cj] if val[abs(l)] == (l > 0))
                crit[cj] = w
                brk[w] += 1
        if len(unsat) < best:
            best = len(unsat)
            if best < 100:
                say(step='min', min_unsat=best, flips=flips)
        if flips % 200000 == 0:
            say(step='progress', flips=flips, unsat=len(unsat), min_unsat=best)
    return {v: val[v] for v in range(1, nv + 1)}, flips


def worker(arm, cnf_path, outdir):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    if arm == 'cdcl':
        X109.worker('cdcl', cnf_path, outdir)
        return
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    name = Path(cnf_path).stem + '__probsat'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    model, flips = probsat_min(cnf, random.Random(f'x109:{Path(cnf_path).stem}'), say)
    p = Path(outdir) / f'{name}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    say(final='model' if ok else 'rejected', flips=flips, reason=why)


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x120_planted_nearmiss', 'one', arm, str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    mins = [e['min_unsat'] for e in ev if 'min_unsat' in e]
    flips = (fin or {}).get('flips') or max([e.get('flips', 0) for e in ev] or [0])
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0,
                min_unsat=0 if fin and fin['final'] == 'model' else (min(mins) if mins else None), flips=flips)


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    import experiments.claude_w6_cold_union as W6
    items = []
    for fam, q in (('naive', False), ('qhidden', True)):
        for n in NS:
            for i in range(PER):
                text = W6.dimacs(planted(n, f'x120q:{n}:{i}' if q else f'x120:{n}:{i}', q)).encode()
                p = work / 'src' / f'{fam}_{n}_{i}.cnf'
                p.write_bytes(text)
                items.append(dict(id=p.stem, family=fam, n=n, m=round(RATIO * n), sha256=hashlib.sha256(text).hexdigest(), path=str(p)))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for it, r in zip(items, ex.map(lambda it: dict(probsat=call('probsat', it['path'], work / 'out'), cdcl=call('cdcl', it['path'], work / 'out')), items)):
            row = dict({k: v for k, v in it.items() if k != 'path'}, **r)
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], ps=(row['probsat']['result'], row['probsat']['cpu'], row['probsat']['min_unsat']), cdcl=(row['cdcl']['result'], row['cdcl']['cpu']))), flush=True)
    s = {f'{fam}_{n}': dict(probsat_models=sum(r['probsat']['result'] == 'model' for r in rows if (r['family'], r['n']) == (fam, n)),
                            cdcl_models=sum(r['cdcl']['result'] == 'model' for r in rows if (r['family'], r['n']) == (fam, n)),
                            probsat_min_unsat_when_missed=sorted(r['probsat']['min_unsat'] for r in rows if (r['family'], r['n']) == (fam, n) and r['probsat']['result'] != 'model'),
                            probsat_cpu=sorted(r['probsat']['cpu'] for r in rows if (r['family'], r['n']) == (fam, n)),
                            cdcl_cpu=sorted(r['cdcl']['cpu'] for r in rows if (r['family'], r['n']) == (fam, n)))
         for fam in ('naive', 'qhidden') for n in NS}
    s['rejected'] = sum(r[a]['result'] == 'rejected' for r in rows for a in ('probsat', 'cdcl'))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(sys.argv[1])
