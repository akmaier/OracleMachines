"""V118: fast allowed-tuple enumeration for `linear_modq` (identical output).

V117's misses spend ~98 % of the time in V105.allowed_tuples, which tests
every local tuple (q^d) against every local clause. Here the falsified tuples
are generated per clause instead: within each group, a clause's literals
restrict the falsifying choices (a negative literal -x pins the choice to x;
a positive literal x excludes x); the product of the per-group sets (other
groups free) is exactly the set of tuples that clause forbids. Allowed =
all tuples minus the union. The result is the same set as V105's, so the
certificate and both checkers are unchanged; V105.allowed_tuples is replaced
by this function while it runs.
Inputs: V117's family (same generator and seed). Comparator: V117's run.

Run from the repository root: python3 -m experiments.claude_v118_fast_local
Written by Opus (Claude Opus 5.5) for todo.md task V118.
"""
from itertools import product
import json
from pathlib import Path
import random

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v110_random_3lin as V110
import experiments.claude_v117_tseitin_modq as V117

OUT = Path('experiments/results/claude-v118-fast-local')
SLOW = V105.allowed_tuples


def fast_allowed(gs, local):
    where = {}
    for gi, g in enumerate(gs):
        for l in g:
            where[l] = gi
    forbidden = set()
    for c in local:
        per = [set(g) for g in gs]
        ok = True
        for l in c:
            if l in where:                       # literal true iff chosen: false iff not chosen
                per[where[l]].discard(l)
            elif -l in where:                    # literal -x false iff x chosen
                per[where[-l]] &= {-l}
            else:
                ok = False                       # a literal outside the vertex: clause never falsified here
                break
        if not ok or any(not p for p in per):
            continue
        forbidden.update(product(*[sorted(p, key=lambda x: gs[i].index(x)) for i, p in enumerate(per)]))
    return [t for t in product(*gs) if t not in forbidden]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(117)                   # V117's generator and seed: the same instances
    rows, mismatches = [], 0
    for q, ds in ((3, (5, 6)), (5, (3, 4))):
        for d in ds:
            for v in (20, 50, 100, 200):
                if (v * d) % 2:
                    continue
                for sat in (False, True):
                    raw = V117.tseitin_q(rng, v, d, q, sat)
                    cnf = [tuple(c) for c in raw]
                    if v == 20:                  # identical output check on every vertex of the smallest size
                        groups, verts = V110.structure(cnf, q)
                        for gs, local in verts:
                            if sorted(SLOW(gs, local)) != sorted(fast_allowed(gs, local)):
                                mismatches += 1
                    V105.allowed_tuples = fast_allowed
                    try:
                        t = V89.safe_trial(cnf, sat, V110.route_for(q))
                    finally:
                        V105.allowed_tuples = SLOW
                    row = dict(q=q, d=d, v=v, truth=sat, clauses=len(raw), linear=t['answer'] is not None,
                               cpu=round(t['cpu_seconds'], 3))
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    u = [r for r in rows if not r['truth']]
    s = dict(unsat=len(u), decided=sum(r['linear'] for r in u), sat_certified=sum(r['linear'] for r in rows if r['truth']),
             max_cpu=max(r['cpu'] for r in u if r['linear']), allowed_tuple_mismatches=mismatches)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
