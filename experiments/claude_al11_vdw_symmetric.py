"""AL11: is AJ4's W(4, 6) n = 72 colouring found by a search restricted to symmetric colourings? (V89 CDCL on AI4's
vdw(4, 6; 72) plus equality clauses x_i = x_j that impose the symmetry.)
Restricted families (all searched; the claim is a model within 60 s in one of them):
  reflection     x_i = x_(73 - i) (palindrome) and x_i = -x_(73 - i) (antipalindrome); 120 s each
  power residue  for p in 73, 79, 83, 89, 97, 101, 103, 107, 109, 113 and every proper divisor r of p - 1: colourings
                 constant on the cosets of the index-r subgroup of Z_p^* (x_i = x_j when ind(i) = ind(j) mod r, i, j <= 72);
                 30 s each (60 s for p = 73)
  cyclic shift   period q = 2 .. 71 (x_i = x_(i+q)); 20 s each
A model would be checked on AJ4's blinded source. Reported: per restriction UNSAT / SAT / timeout, CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al11_vdw_symmetric
Written by Opus (Claude Opus 5.5) for todo.md task AL11.
"""
from collections import Counter
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/al11-vdw-symmetric')
N = 72


def solve(extra, cap):
    import experiments.claude_ai4_van_der_waerden as AI4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    base = AI4.vdw(4, 6, N)
    t = time.process_time()
    try:
        res = V93.run_slice(lambda: V89.cdcl([list(c) for c in base + extra], Counter()), cap)
    except V93.Slice:
        res = None
    st = res[0] if res else 'timeout'
    model = ''.join('1' if res[1].get(i) else '0' for i in range(1, N + 1)) if st == 'SAT' else None
    return st, round(time.process_time() - t, 2), model


def eq(i, j, neg=False):
    return [(-i, -j), (i, j)] if neg else [(-i, j), (i, -j)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, neg in (('palindrome', False), ('antipalindrome', True)):
        st, cpu, m = solve([c for i in range(1, 37) for c in eq(i, 73 - i, neg)], 120)
        rows.append(dict(family='reflection', restriction=name, result=st, cpu=cpu, model=m))
    for p in (73, 79, 83, 89, 97, 101, 103, 107, 109, 113):
        g = next(g for g in range(2, p) if len({pow(g, k, p) for k in range(p - 1)}) == p - 1)
        ind = {pow(g, k, p): k for k in range(p - 1)}
        for r in [d for d in range(2, p - 1) if (p - 1) % d == 0]:
            extra = []
            for i in range(1, N + 1):
                rep = min(j for j in range(1, N + 1) if ind[j] % r == ind[i] % r)
                if rep != i:
                    extra += eq(i, rep)
            st, cpu, m = solve(extra, 60 if p == 73 else 30)
            rows.append(dict(family='power_residue', restriction=f'p{p}_r{r}', result=st, cpu=cpu, model=m))
    for q in range(2, N):
        st, cpu, m = solve([c for i in range(1, N + 1 - q) for c in eq(i, i + q)], 20)
        rows.append(dict(family='cyclic_shift', restriction=f'q{q}', result=st, cpu=cpu, model=m))
    s = dict(load=os.getloadavg(), searched=len(rows),
             by_family={f: dict(Counter(r['result'] for r in rows if r['family'] == f)) for f in ('reflection', 'power_residue', 'cyclic_shift')},
             first_unsat_free_period=min((int(r['restriction'][1:]) for r in rows if r['family'] == 'cyclic_shift' and r['result'] != 'UNSAT'), default=None),
             models=[r for r in rows if r['model']], total_cpu=round(sum(r['cpu'] for r in rows), 1))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
