"""V34: local-search variants on the SAT sources V27's WalkSAT misses.

Inputs: V13's SAT presentations and F114's SAT unknowns that V27 did not
decide on every seed. Each variant gets the whole 10 CPU-second trial()
budget on its own (no F114 route in front -- the question is the search),
seeds 0, 1, 2; every model checked on the original clauses by trial().
Variants:
  walksat_p  -- V27's WalkSAT with noise p in {0.2, 0.35, 0.5, 0.6};
  probsat    -- probSAT (break-only, polynomial, cb = 2.06 for 3-SAT,
                eps = 1): flip a variable of a random unsatisfied clause
                with probability proportional to (eps + break)^-cb.
Reported per variant: solved on all seeds / any seed, median flips and CPU
per solve.

Run from the repository root: python3 -m experiments.claude_v34_local_search_variants
Written by Opus (Claude Opus 5.5) for todo.md task V34.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f114_union as F114
import experiments.claude_v13_tuned_panel as V13
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v34-local-search-variants')
V27 = Path('experiments/results/claude-v27-local-search/run.json')


def search(clauses, rng, work, mode, p=0.5, cb=2.06, eps=1.0):
    vs = sorted({abs(l) for c in clauses for l in c})
    n = len(vs)
    occ = {}
    for i, c in enumerate(clauses):
        for l in c:
            occ.setdefault(l, []).append(i)
    while True:
        val = {v: rng.random() < 0.5 for v in vs}
        cnt = [sum(val[abs(l)] == (l > 0) for l in c) for c in clauses]
        unsat = [i for i, k in enumerate(cnt) if k == 0]
        pos = {i: j for j, i in enumerate(unsat)}

        def brk(l):
            v = abs(l)
            t = v if val[v] else -v
            return sum(cnt[i] == 1 for i in occ.get(t, ()))

        for _ in range(10 * n):
            if not unsat:
                return val
            work['flips'] += 1
            c = clauses[unsat[rng.randrange(len(unsat))]]
            if mode == 'probsat':
                w = [(eps + brk(l)) ** -cb for l in c]
                x = rng.random() * sum(w)
                for l, wl in zip(c, w):
                    x -= wl
                    if x <= 0:
                        break
            elif rng.random() < p:
                l = c[rng.randrange(len(c))]
            else:
                l = min(c, key=brk)
            v = abs(l)
            old = v if val[v] else -v
            val[v] = not val[v]
            for i in occ.get(old, ()):
                cnt[i] -= 1
                if cnt[i] == 0:
                    pos[i] = len(unsat)
                    unsat.append(i)
            for i in occ.get(-old, ()):
                if cnt[i] == 0:
                    j = pos.pop(i)
                    last = unsat.pop()
                    if last != i:
                        unsat[j] = last
                        pos[last] = j
                cnt[i] += 1


VARIANTS = [('walksat_0.2', 'walk', 0.2), ('walksat_0.35', 'walk', 0.35), ('walksat_0.5', 'walk', 0.5),
            ('walksat_0.6', 'walk', 0.6), ('probsat', 'probsat', None)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v27 = json.loads(V27.read_text())['rows']
    missed = {}
    for r in v27:
        if r['truth'] and r['group'] in ('f114', 'v13'):
            missed.setdefault(r['name'], []).append(r['new'])
    want = {n for n, v in missed.items() if not all(v)}
    srcs = [(x['name'], x['raw']) for x in F114.inputs() if x['name'] in want]
    srcs += [(x['name'], x['raw']) for x in V13.inputs()[0] if x['name'] in want]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for name, raw in srcs:
            cnf = [tuple(c) for c in R.physical_normalize([tuple(c) for c in raw], Counter())]
            for tag, mode, p in VARIANTS:
                for seed in (0, 1, 2):
                    def route(raw_, work, mode=mode, p=p, seed=seed):
                        val = search(cnf, random.Random(seed), work, mode, p if p is not None else 0.5)
                        return True, {abs(l): val.get(abs(l), False) for c in raw_ for l in c}
                    t = trial([tuple(c) for c in raw], True, route, cutoff=True)
                    row = dict(name=name, variant=tag, seed=seed, solved=t['answer'] is not None,
                               cpu=round(t['cpu_seconds'], 3), flips=t['work']['flips'])
                    rows.append(row)
                    log.write(json.dumps(row) + '\n')
                    log.flush()
                    print(json.dumps(row), flush=True)
    s = {}
    names = {r['name'] for r in rows}
    for tag, _, _ in VARIANTS:
        g = [r for r in rows if r['variant'] == tag]
        sol = sorted(r['cpu'] for r in g if r['solved'])
        s[tag] = dict(sources=len(names),
                      all_seeds=sum(all(r['solved'] for r in g if r['name'] == n) for n in names),
                      any_seed=sum(any(r['solved'] for r in g if r['name'] == n) for n in names),
                      median_cpu=sol[len(sol) // 2] if sol else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
