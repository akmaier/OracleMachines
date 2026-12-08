"""V23: how V15's orientation proofs grow with the number of groups g.

Generators (their own code, new seeds): F18 base + F30 cross tables
('f18'), F80's base2 + tables2 ('f80'), F101's base3 + tables3 ('f101');
g in {6, 8, 10, 12}, 8 sources each. Truth by Z3 on the original clauses.
Per source: clash groups (F67.C17_groups_and_covers under F42's rule), the
2^g orientation leaves, the share refuted by UP alone (V18's engine), leaves
closed by one group's cover split, leaves not closed; for UNSAT sources the
V15 proof (lines) and V18's check (CPU); for SAT sources only the leaf
census (a SAT source must have an unrefuted leaf).

Run from the repository root: python3 -m experiments.claude_v23_orientation_growth
Written by Opus (Claude Opus 5.5) for todo.md task V23.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
import time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_v15_pr_export as V15
import experiments.claude_v18_fast_rup as V18
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables as tables30
from experiments.claude_f80_second_family import base2, tables2
from experiments.claude_f101_third_family import base3, tables3
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle

OUT = Path('experiments/results/claude-v23-orientation-growth')
SEED, PER = 20261213, 8


def make(fam, g, rng):
    if fam == 'f18':
        raw, ports = base(g)
        for i, x, j, y in tables30(rng, g):
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
    elif fam == 'f80':
        raw, ports = base2(g)
        for t in tables2(rng, g):
            lits = [ports[i][x] for i, x in t]
            raw = add_table(raw, lits + [lits[1]] if len(lits) == 2 else lits)
    else:
        raw, ports, _ = base3(g, rng)
        for t in tables3(rng, g):
            lits = [ports[i][x] for i, x in t]
            raw = add_table(raw, lits + [lits[1]] if len(lits) == 2 else lits)
    return [tuple(c) for c in raw]


def census(cnf):
    with F42.both_sides():
        groups = F67.C17_groups_and_covers(cnf)['groups']
        covs = F67.structure(cnf)[2]
    plus = [sorted({p for pr in g for p in pr['plus']}) for g in groups]
    minus = [sorted({m for pr in g for m in pr['minus']}) for g in groups]
    e = V18.Engine([tuple(c) for c in cnf])
    off = lambda o: [q for gi, x in enumerate(o) for q in (minus[gi] if x == '+' else plus[gi])]
    up_ref = 0
    for o in product('+-', repeat=len(plus)):
        up_ref += e.assumptions_conflict([-q for q in off(o)])
    return plus, minus, covs, up_ref


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam in ('f18', 'f80', 'f101'):
            for g in (6, 8, 10, 12):
                for s in range(PER):
                    raw = make(fam, g, rng)
                    cnf = R.physical_normalize(raw, Counter())
                    truth = oracle(cnf)
                    t0 = time.process_time()
                    try:
                        plus, minus, covs, up_ref = census(cnf)
                    except Exception as ex:
                        row = dict(family=fam, g=g, seed=s, truth=truth, error=type(ex).__name__)
                        rows.append(row)
                        print(json.dumps(row), flush=True)
                        continue
                    t1 = time.process_time()
                    row = dict(family=fam, g=g, seed=s, truth=truth, variables=len({abs(l) for c in cnf for l in c}),
                               clauses=len(cnf), groups=len(plus), leaves=2 ** len(plus), up_refuted=up_ref,
                               census_cpu=round(t1 - t0, 2))
                    if not truth and len(plus) == g:
                        V15.orientation_proof.closed = []
                        proof, bad = V18.build_fast(cnf, plus, minus, covs)
                        t2 = time.process_time()
                        if proof is None:
                            row.update(proof='leaf not closed', leaf=bad)
                        else:
                            ok, _ = V18.check([tuple(c) for c in cnf], proof)
                            row.update(proof='accepted' if ok else 'rejected', lines=len(proof),
                                       closed_by_cover_split=len(V15.orientation_proof.closed),
                                       build_cpu=round(t2 - t1, 2), check_cpu=round(time.process_time() - t2, 2))
                    rows.append(row)
                    log.write(json.dumps(row) + '\n')
                    log.flush()
                    print(json.dumps(row), flush=True)
    s = {}
    for fam in ('f18', 'f80', 'f101'):
        for g in (6, 8, 10, 12):
            rs = [r for r in rows if r['family'] == fam and r['g'] == g and 'leaves' in r]
            u = [r for r in rs if not r['truth']]
            s[f'{fam}_g{g}'] = dict(
                sources=len(rs), unsat=len(u),
                groups_recovered=sum(r['groups'] == g for r in rs),
                up_share_unsat=round(sum(r['up_refuted'] for r in u) / max(1, sum(r['leaves'] for r in u)), 4),
                up_share_sat=round(sum(r['up_refuted'] for r in rs if r['truth']) /
                                   max(1, sum(r['leaves'] for r in rs if r['truth'])), 4),
                proofs_accepted=sum(r.get('proof') == 'accepted' for r in u),
                leaf_not_closed=sum(r.get('proof') == 'leaf not closed' for r in u),
                cover_split_leaves=sum(r.get('closed_by_cover_split', 0) for r in u),
                lines_max=max((r.get('lines', 0) for r in u), default=0),
                check_cpu_max=max((r.get('check_cpu', 0) for r in u), default=0))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
