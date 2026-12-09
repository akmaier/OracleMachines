"""V116: held-out variants of the ordering principle.

V95's direct proof uses only transitivity, antisymmetry and the
'every element has a predecessor' clauses; its detection uses the predecessor
clauses and the antisymmetry partners. Variants (UNSAT by construction):
  partial     totality clauses dropped (a strict partial order on a finite
              set still has a minimal element)
  aux_trans   transitivity through auxiliaries: (-x_ij v -x_jk v b_ijk),
              (-b_ijk v x_ik)
  noise       2n random 3-clauses added
  all three combined
SAT near-misses: each variant with one predecessor clause dropped. Renamed
copies of everything. n = 10, 15, 20, 30. Routes: V95's route, V89 CDCL;
10 CPU s each.

Run from the repository root: python3 -m experiments.claude_v116_ordering_variants
Written by Opus (Claude Opus 5.5) for todo.md task V116.
"""
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v95_ordering_proofs as V95

OUT = Path('experiments/results/claude-v116-ordering-variants')


def ordering(rng, n, partial, aux, noise, drop_pred):
    x, raw = {}, []
    for i in range(n):
        for j in range(n):
            if i != j:
                x[(i, j)] = len(x) + 1
    top = [len(x)]
    raw += [(-x[(i, j)], -x[(j, i)]) for i, j in combinations(range(n), 2)]
    if not partial:
        raw += [(x[(i, j)], x[(j, i)]) for i, j in combinations(range(n), 2)]
    for i in range(n):
        for j in range(n):
            for k in range(n):
                if len({i, j, k}) == 3:
                    if aux:
                        top[0] += 1
                        b = top[0]
                        raw += [(-x[(i, j)], -x[(j, k)], b), (-b, x[(i, k)])]
                    else:
                        raw.append((-x[(i, j)], -x[(j, k)], x[(i, k)]))
    preds = [tuple(x[(j, i)] for j in range(n) if j != i) for i in range(n)]
    raw += preds[1:] if drop_pred else preds
    if noise:
        allv = list(range(1, top[0] + 1))
        for _ in range(2 * n):
            raw.append(tuple(v if rng.random() < 0.5 else -v for v in rng.sample(allv, 3)))
    return raw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(116)
    variants = [('partial', True, False, False), ('aux_trans', False, True, False), ('noise', False, False, True),
                ('all', True, True, True)]
    rows = []
    for name, partial, aux, noise in variants:
        for n in (10, 15, 20, 30):
            for drop in (False, True):
                raw = ordering(rng, n, partial, aux, noise, drop)
                # a dropped predecessor clause makes the order satisfiable only without noise;
                # with noise the truth of the near-miss is not known by construction: skip it
                if drop and noise:
                    continue
                truth = drop
                for ren in (False, True):
                    inp = V88.rename([tuple(c) for c in raw], f'116:{name}:{n}:{drop}') if ren else [tuple(c) for c in raw]
                    row = dict(variant=name, n=n, renamed=ren, truth=truth, clauses=len(raw))
                    for tag, r in (('v95', V95.route), ('cdcl', V89.route)):
                        t = V89.safe_trial(inp, truth, r)
                        row[tag] = t['answer'] is not None
                        row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    s = {}
    for name, *_ in variants:
        g = [r for r in rows if r['variant'] == name and not r['truth']]
        s[name] = dict(unsat=len(g), v95=sum(r['v95'] for r in g), cdcl=sum(r['cdcl'] for r in g),
                       sat=sum(r['variant'] == name and r['truth'] for r in rows),
                       sat_certified=sum(r['v95'] for r in rows if r['variant'] == name and r['truth']))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
