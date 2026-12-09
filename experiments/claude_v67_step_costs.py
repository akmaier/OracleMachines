"""V67 (preparation): per-step CPU of the candidate steps before freezing.

V48 regressed because a step's cost on large non-matching inputs was never
measured before the freeze. This script measures, on V38's 2,178 controls and
V54's 40 SAT controls, the CPU and decisions of each candidate V67 step alone
(10 CPU s cap each via trial()):
  hall     V63's union Hall step with the overlap part bounded (ROUNDS = 20,
           no backtracking)
  capacity V70's noise-robust capacity step (direct proofs, CDCL fallback)
(A bounded WalkSAT slice was also considered for V56's 13 large SAT matching
misses; it solved 0 / 13 at 0.5 and 2 s in a pre-test and is not measured.)
Run from the repository root: python3 -m experiments.claude_v67_step_costs
Written by Opus (Claude Opus 5.5) for todo.md task V67.
"""
from collections import Counter
import json
from pathlib import Path
import random
import time

import experiments.claude_v55_fast_hall as V55
import experiments.claude_v59_overlap_hall as V59
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v67-ordered-certified')
WALK_SECONDS = 0.5
ROUNDS = 20


def walk(clauses, rng, work, seconds):
    """V27's WalkSAT with a CPU bound; returns a model or None."""
    t0 = time.process_time()
    vs = sorted({abs(l) for c in clauses for l in c})
    n = len(vs)
    occ = {}
    for i, c in enumerate(clauses):
        for l in c:
            occ.setdefault(l, []).append(i)
    while time.process_time() - t0 < seconds:
        val = {v: rng.random() < 0.5 for v in vs}
        cnt = [sum(val[abs(l)] == (l > 0) for l in c) for c in clauses]
        unsat = [i for i, k in enumerate(cnt) if k == 0]
        pos = {i: j for j, i in enumerate(unsat)}

        def drop(i):
            j = pos.pop(i)
            last = unsat.pop()
            if last != i:
                unsat[j] = last
                pos[last] = j
        for f in range(10 * n):
            if not unsat:
                return val
            if f % 256 == 0 and time.process_time() - t0 >= seconds:
                return None
            c = clauses[unsat[rng.randrange(len(unsat))]]
            if rng.random() < 0.5:
                l = c[rng.randrange(len(c))]
            else:
                def breaks(l):
                    v = abs(l)
                    false_lit = v if val[v] else -v
                    return sum(cnt[i] == 1 for i in occ.get(false_lit, ()))
                l = min(c, key=breaks)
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
                    drop(i)
                cnt[i] += 1
        work['v67_walk_restarts'] += 1
    return None


def walk_route(raw, work):
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    if not cnf or any(len(c) == 0 for c in cnf):
        return None, None
    val = walk(cnf, random.Random(67), work, WALK_SECONDS)
    if val is None:
        return None, None
    work['step_v67_walk'] += 1
    return True, {abs(l): val.get(abs(l), False) for c in raw for l in c}


GATE = 0.8
CAP_BUDGET = 2.0


class Budget(Exception):
    pass


def capacity_shaped(cnf):
    """Search gate (soundness-neutral): the fraction of pigeon variables (variables of all-positive clauses)
    that occur positively in some other clause made only of pigeon variables. Capacity families with an
    encoding have 0, with noise up to 0.64; F114's group sources have 1.0."""
    pig = [c for c in cnf if len(c) >= 2 and all(l > 0 for l in c)]
    pv = {l for c in pig for l in c}
    if not pv:
        return False
    pos = {l for c in cnf if not (len(c) >= 2 and all(x > 0 for x in c)) and all(abs(x) in pv for x in c)
           for l in c if l > 0}
    return len(pos) / len(pv) <= GATE


def capacity_route(raw, work):
    """V74's capacity step behind the gate and a CPU budget (checked before every proof attempt)."""
    import experiments.claude_v68_direct_proofs as V68
    import experiments.claude_v74_single_clause_holes as V74
    cnf = [tuple(c) for c in raw]
    if not capacity_shaped(cnf):
        work['v67_capacity_gated'] += 1
        return None, None
    deadline = time.process_time() + CAP_BUDGET
    orig = V68.direct_proof

    def bounded(*a, **k):
        if time.process_time() > deadline:
            raise Budget
        return orig(*a, **k)
    V68.direct_proof = bounded
    try:
        return V74.route(raw, work)
    except Budget:
        work['v67_capacity_budget'] += 1
        return None, None
    finally:
        V68.direct_proof = orig


def hall_route(raw, work):
    saved = V59.ROUNDS
    V59.ROUNDS = ROUNDS
    try:
        for r in (V55.route, V55.shaped_route, V59.route):
            a, m = r(raw, work)
            if a is not None:
                return a, m
        return None, None
    finally:
        V59.ROUNDS = saved


def main():
    import experiments.claude_v38_cdcl_vs_union as V38
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_v70_robust_holes as V70
    OUT.mkdir(parents=True, exist_ok=True)
    steps = (('capacity', capacity_route),)
    items = [('v38', g, p, n, raw, t) for g, p, n, raw, t, *_ in V38.items()]
    items += [('v54', 'v54', f, f'{f}_{a}_{r}_{s}', raw, t) for f, a, r, s, raw, t in V54.instances() if t]
    rows = []
    with open(OUT / 'step_costs_gated.jsonl', 'w') as log:
        for src, g, p, n, raw, truth in items:
            row = dict(source=src, group=g, panel=p, name=n, truth=truth)
            for tag, r in steps:
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in ('v38', 'v54'):
        g = [r for r in rows if r['source'] == src]
        for tag, _ in steps:
            cpus = sorted(r[f'{tag}_cpu'] for r in g)
            s[f'{src}|{tag}'] = dict(n=len(g), decided=sum(r[tag] for r in g),
                                     decided_sat=sum(r[tag] and r['truth'] for r in g),
                                     over_0_5s=sum(c > 0.5 for c in cpus), over_1s=sum(c > 1 for c in cpus),
                                     max=cpus[-1], median=cpus[len(cpus) // 2], total=round(sum(cpus), 1))
    (OUT / 'step_costs_gated.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
