"""X160: clause-weighted probSAT on shaped-Hall SAT (SAT witness, after X148 / X151).

X148: X109's probSAT finds models at a = 200 but none at a = 400 in 120 s; X151: search restricted to perfect matchings
finds none at all. Here probSAT keeps the full assignment space but weights clauses:
  static4   the matching block's clauses (X151's recognition: at-least-one per left group, at-most-one pairs per right
            group) have weight 4, the noise clauses weight 1
  adaptive  all weights start at 1; every 2,000 flips the weight of every currently violated clause grows by 1
            (a breakout / SAPS-like rule, no smoothing)
Step rule: pick a violated clause uniformly; flip one of its variables with probability proportional to
(eps + break_w)^-cb, where break_w is the total weight of the clauses that would become violated (X109's c_b = 2.3, eps = 1).
Seed 'x160:<id>:<arm>'; 60 s CPU per run in its own process; every model checked against every clause.
Inputs: AA17's 7 residual, X148's 20 fresh (a = 200 / 400) and X151's 10 fresh a = 600.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x160_weighted_probsat AA17DIR X148WORK X151WORK
  python3 -m experiments.claude_x160_weighted_probsat one ARM CNF ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X160.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x160-weighted-probsat')
SLICE = 60
CB, EPS = 2.3, 1.0


def wprobsat(cnf, weight, rng, deadline, adaptive):
    nv = max(abs(l) for c in cnf for l in c)
    val = [False] + [rng.random() < 0.5 for _ in range(nv)]
    occ = [[] for _ in range(2 * nv + 2)]
    idx = lambda l: 2 * abs(l) + (l < 0)
    for ci, c in enumerate(cnf):
        for l in c:
            occ[idx(l)].append(ci)
    w = list(weight)
    ntrue = [0] * len(cnf)
    crit = [0] * len(cnf)
    brk = [0.0] * (nv + 1)
    unsat, pos = [], [-1] * len(cnf)
    for ci, c in enumerate(cnf):
        t = [l for l in c if val[abs(l)] == (l > 0)]
        ntrue[ci] = len(t)
        if not t:
            pos[ci] = len(unsat)
            unsat.append(ci)
        elif len(t) == 1:
            crit[ci] = abs(t[0])
            brk[abs(t[0])] += w[ci]
    flips = 0
    while unsat:
        if (flips & 1023) == 0 and time.process_time() > deadline:
            return None, flips
        if adaptive and flips and flips % 2000 == 0:
            for ci in unsat:
                w[ci] += 1
        ci = unsat[rng.randrange(len(unsat))]
        c = cnf[ci]
        ps = [(EPS + brk[abs(l)]) ** -CB for l in c]
        r = rng.random() * sum(ps)
        for l, p in zip(c, ps):
            r -= p
            if r <= 0:
                break
        v = abs(l)
        val[v] = not val[v]
        flips += 1
        tl = v if val[v] else -v                          # the literal that became true
        for cj in occ[idx(tl)]:
            ntrue[cj] += 1
            if ntrue[cj] == 1:                            # was violated
                p = pos[cj]
                last = unsat.pop()
                if last != cj:
                    unsat[p] = last
                    pos[last] = p
                pos[cj] = -1
                crit[cj] = v
                brk[v] += w[cj]
            elif ntrue[cj] == 2:
                brk[crit[cj]] -= w[cj]
                crit[cj] = 0
        for cj in occ[idx(-tl)]:                          # the literal that became false
            ntrue[cj] -= 1
            if ntrue[cj] == 0:
                brk[v] -= w[cj]
                crit[cj] = 0
                pos[cj] = len(unsat)
                unsat.append(cj)
            elif ntrue[cj] == 1:
                u = next(l2 for l2 in cnf[cj] if val[abs(l2)] == (l2 > 0))
                crit[cj] = abs(u)
                brk[abs(u)] += w[cj]
    return {v: val[v] for v in range(1, nv + 1)}, flips


def one(arm, path, sid):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_x151_matching_search as X151
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t = time.process_time()
    weight = [1] * len(cnf)
    if arm == 'static4':
        rec = X151.recognize(cnf)
        if rec is not None:
            noise = set(map(tuple, rec[1]))
            weight = [1 if tuple(c) in noise else 4 for c in cnf]
    model, flips = wprobsat(cnf, weight, random.Random(f'x160:{sid}:{arm}'), t + SLICE, arm == 'adaptive')
    ok = model is not None and all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
    print(json.dumps(dict(id=sid, arm=arm, result='model' if ok else ('bad_model' if model else 'none'), cpu=round(time.process_time() - t, 2), flips=flips)))


def main(aa17dir, x148work, x151work):
    import experiments.claude_x148_hall_sat_residual as X148
    OUT.mkdir(parents=True, exist_ok=True)
    items = [(s, 'residual', Path(aa17dir) / 'src' / f'{s}.cnf') for s in X148.RESIDUAL]
    items += [(p.stem, 'fresh', p) for p in sorted(Path(x148work).glob('fresh_*.cnf'))]
    items += [(p.stem, 'fresh600', p) for p in sorted(Path(x151work).glob('fresh_600_*.cnf'))]
    jobs = [(it, arm) for it in items for arm in ('static4', 'adaptive')]

    def go(job):
        (sid, part, p), arm = job
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x160_weighted_probsat', 'one', arm, str(p), sid], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(ev[-1] if ev else dict(id=sid, arm=arm, result='error', stderr=pr.stderr[-300:]), set=part)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(go, jobs):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(row), flush=True)
    x148 = {(json.loads(l)['id'], json.loads(l)['solver']): json.loads(l) for l in open('experiments/results/x148-hall-sat-residual/run.jsonl')}
    s = {}
    for part in ('residual', 'fresh', 'fresh600'):
        for a in (200, 400, 600):
            g = [r for r in rows if r['set'] == part and f'_{a}_' in r['id']]
            if not g:
                continue
            key = f'{part} a={a}'
            s[key] = {arm: dict(n=sum(r['arm'] == arm for r in g), models=sum(r['arm'] == arm and r['result'] == 'model' for r in g),
                                cpu=sorted(r['cpu'] for r in g if r['arm'] == arm and r['result'] == 'model')) for arm in ('static4', 'adaptive')}
            ids = {r['id'] for r in g}
            s[key]['x148_probsat_120s'] = sum(x148.get((i, 'probsat'), {}).get('result') == 'model' for i in ids)
    s['bad_models'] = sum(r['result'] == 'bad_model' for r in rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        one(*sys.argv[2:5])
    else:
        main(*sys.argv[1:4])
