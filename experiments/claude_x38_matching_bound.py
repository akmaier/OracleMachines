"""X38: a bound on component solves for the SAT matching models (X6, X24).

Tight weak-PHP siblings PHP(kn, n) (m = kn pigeons, n holes of capacity k,
every pigeon may use every hole), holes encoded by W112's adder or W111's
modulo totalizer (k = 2), plus X24's perturbed instances.
Claims (proved in the doc; counts of calls to V89 on one hole component):
  X6 matching   capacity probe: a binary search over t in [0, |occ_h|] per
                hole, at most ceil(log2(m + 1)) solves per hole; then one
                reconstruction solve per hole:
                  solves <= n (ceil(log2(m + 1)) + 1)
  X24 oracle    if every hole is symmetric (feasible sets = all subsets of
                size <= k) and the instance is tight, least-loaded placement
                never meets a full hole before all holes hold k pigeons:
                  oracle calls = m  (each pigeon accepted at its first test)
                no assumption on the size of a component solve (CDCL).
Measured: the exact counts on originals n = 16, 32, 64, 128 (both families),
and on X24's perturbed instances at n = 16, 32 (where symmetry may fail):
the first instance exceeding each bound is the first violated assumption.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x38_matching_bound
Written by Opus (Claude Opus 5.5) for todo.md task X38.
"""
from collections import Counter
from math import ceil, log2
import json
from pathlib import Path

import experiments.claude_x6_sat_siblings as X6
import experiments.claude_x24_oracle_matching as X24

OUT = Path('experiments/results/x38-matching-bound')


def count_x6(cnf):
    calls = Counter()
    orig = X6.cdcl

    def counted(clauses):
        calls['solves'] += 1
        return orig(clauses)
    X6.cdcl = counted
    try:
        model, why = X6.matching_model(cnf, {})
    finally:
        X6.cdcl = orig
    return calls['solves'], model is not None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fam in ('adder', 'mto'):
        for n in (16, 32, 64, 128):
            cnf = [tuple(c) for c in X6.sibling(fam, n)]
            m = X6.K * n
            s6, ok6 = count_x6(cnf)
            st = Counter()
            mod = X24.oracle_matching(cnf, st)
            rows.append(dict(family=fam, n=n, m=m, presentation='original',
                             x6_solves=s6, x6_bound=n * (ceil(log2(m + 1)) + 1), x6_ok=ok6,
                             x24_calls=st['oracle_calls'], x24_bound=m, x24_ok=mod is not None))
            print(json.dumps(rows[-1]), flush=True)
    for fam, n, name, cnf in X24.panel():
        if n > 32 or name == 'original':
            continue
        cnf = [tuple(c) for c in cnf]
        m = X6.K * n
        s6, ok6 = count_x6(cnf)
        st = Counter()
        mod = X24.oracle_matching(cnf, st)
        rows.append(dict(family=fam, n=n, m=m, presentation=name, x6_solves=s6, x6_bound=n * (ceil(log2(m + 1)) + 1), x6_ok=ok6,
                         x24_calls=st['oracle_calls'], x24_bound=m, x24_ok=mod is not None))
    orig = [r for r in rows if r['presentation'] == 'original']
    pert = [r for r in rows if r['presentation'] != 'original']
    s = dict(originals=dict(n=len(orig), x6_within=sum(r['x6_solves'] <= r['x6_bound'] for r in orig),
                            x24_equal_m=sum(r['x24_calls'] == r['x24_bound'] for r in orig)),
             perturbed=dict(n=len(pert), x6_within=sum(r['x6_solves'] <= r['x6_bound'] for r in pert),
                            x24_equal_m=sum(r['x24_calls'] == r['x24_bound'] for r in pert),
                            x24_over_m=sum(r['x24_calls'] > r['x24_bound'] for r in pert),
                            x24_over_m_but_found=sum(r['x24_calls'] > r['x24_bound'] and r['x24_ok'] for r in pert),
                            x24_max_ratio=round(max(r['x24_calls'] / r['x24_bound'] for r in pert), 2)),
             first_x24_violation=next((dict(family=r['family'], n=r['n'], instance=r['presentation'], calls=r['x24_calls'], m=r['m'])
                                       for r in pert if r['x24_calls'] > r['x24_bound']), None))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
