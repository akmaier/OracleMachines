"""W20: negative control for W8b's occurrence-count moduli.

W8b's blind eo_modq takes as candidate moduli the most common numbers of
groups a variable occurs in (at most 4, values 2..11). Constructions (Count
type: element e must be covered by exactly one chosen block; UNSAT iff no
exact cover exists, here guaranteed by q not dividing n for blocks whose
sizes are all multiples of q; SAT siblings have q | n and a planted cover):
  mixed      blocks of size q and 2q, 70 % of size 2q (so 2q is the top count)
  multiples  blocks of size q, 2q, 3q in equal numbers
  dummy      the plain family (size-q blocks) plus, for every block variable
             b, one dummy exactly-one pair (b, d_b) over a fresh d_b: every
             block variable then occurs in q + 1 groups, so q is never a
             candidate; still UNSAT (the dummies are satisfiable by d_b = -b)
q = 3, 5; n = 31 / 32 (q = 3, UNSAT / SAT 30) and 51 / 50 (q = 5); 2n blocks;
renamed copies. Arms (10 CPU s, trial()): W8b's blind step alone; V109's
step with the true q given (comparator); W8b's frozen route.

Run from the repository root: python3 -m experiments.claude_w20_modulus_control
Written by Opus (Claude Opus 5.5) for todo.md task W20.
"""
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_v101_count3 as V101
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b

OUT = Path('experiments/results/w20-modulus-control')


def blocks_for(rng, n, sizes, weights, sat, q):
    blocks = set()
    if sat:
        perm = rng.sample(range(n), n)
        i = 0
        while i < n:
            s = q if n - i < 2 * q or rng.random() < 0.5 else 2 * q
            s = s if s in sizes else q
            blocks.add(tuple(sorted(perm[i:i + s])))
            i += s
    while len(blocks) < 2 * n:
        s = rng.choices(sizes, weights)[0]
        blocks.add(tuple(sorted(rng.sample(range(n), s))))
    return sorted(blocks)


def dummy(raw):
    top = max(abs(l) for c in raw for l in c)
    vs = sorted({abs(l) for c in raw for l in c})
    out = list(raw)
    for i, v in enumerate(vs):
        d = top + i + 1
        out += [(v, d), (-v, -d)]
    return out


def instances():
    rng = random.Random(2020)
    out = []
    for q, nu, ns in ((3, 31, 30), (5, 51, 50)):
        for n, sat in ((nu, False), (ns, True)):
            out.append(('mixed', q, n, sat, V101.count_cnf(n, blocks_for(rng, n, [q, 2 * q], [3, 7], sat, q))))
            out.append(('multiples', q, n, sat, V101.count_cnf(n, blocks_for(rng, n, [q, 2 * q, 3 * q], [1, 1, 1], sat, q))))
            out.append(('dummy', q, n, sat, dummy(V101.count_cnf(n, blocks_for(rng, n, [q], [1], sat, q)))))
    base = list(out)
    for c, q, n, sat, raw in base:
        out.append((c + '_renamed', q, n, sat, V88.rename([tuple(x) for x in raw], f'w20:{c}:{q}:{n}')))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for c, q, n, sat, raw in instances():
        cnf = [tuple(x) for x in raw]
        gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + V100.prepass_groups(cnf)))
        row = dict(construction=c, q=q, n=n, truth=sat, candidates=W8b.modq_candidates([g for g in gs if len(g) >= 2]))
        for tag, r in (('blind_step', W8b.modq_blind), ('given_q', V109.make_route(q)), ('w8b_route', W8b.route)):
            t = V89.safe_trial(cnf, sat, r)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = {}
    for c in dict.fromkeys(r['construction'] for r in rows):
        for sat in (False, True):
            g = [r for r in rows if r['construction'] == c and r['truth'] == sat]
            s[f'{c}|{"SAT" if sat else "UNSAT"}'] = dict(n=len(g), candidates=[r['candidates'] for r in g],
                                                         **{a: sum(r[a] for r in g) for a in ('blind_step', 'given_q', 'w8b_route')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
