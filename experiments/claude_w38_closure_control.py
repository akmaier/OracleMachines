"""W38: negative control for the closure pre-pass (W16 / W19).

Closure (one propagation per literal) declares the pair a, b excluded iff
the binary clause is present, -b follows from a (or -a from b), or a or b
fails alone. The full pre-pass also accepts pairs whose conflict needs a
and b TOGETHER. Construction where every exclusion is of that kind:
  split exclusions  for each pair a, b of a group: (-a v -b v y), (-a v -b v -y)
                    with a fresh y (equivalent to (-a v -b); unit
                    propagation from {a, b} conflicts, from a alone nothing)
in Count_q (2n random q-blocks; groups = elements), q = 3, 5; n = 31 / 51
(UNSAT) and SAT siblings; renamed copies. Arms (10 CPU s): W8b's blind step
with the full pre-pass, with closure; V89 CDCL. Also: on W19's controls lost
by closure, the number of group-candidate pairs that only the full test
excludes ('joint' pairs).

Run from the repository root: python3 -m experiments.claude_w38_closure_control
Written by Opus (Claude Opus 5.5) for todo.md task W38.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/w38-closure-control')


def split_count(rng, n, q, sat):
    blocks, planted = set(), []
    if sat:
        perm = rng.sample(range(n), n)
        blocks |= {tuple(sorted(perm[i:i + q])) for i in range(0, n, q)}
    while len(blocks) < 2 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), q))))
    blocks = sorted(blocks)
    var = {b: i + 1 for i, b in enumerate(blocks)}
    top = len(var)
    raw = []
    for e in range(n):
        vs = [var[b] for b in blocks if e in b]
        raw.append(tuple(vs))
        for a, b in combinations(vs, 2):
            top += 1
            raw += [(-a, -b, top), (-a, -b, -top)]
    return raw


def closure_step(raw, work):
    V100.prepass_groups = W16.closure_groups
    try:
        return W8b.modq_blind(raw, work)
    finally:
        V100.prepass_groups = W19_FULL


W19_FULL = V100.prepass_groups


def joint_pairs(cnf):
    cs = {frozenset(c) for c in cnf}
    e, S = W16.closure_engine(cnf)
    full_e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    joint = total = 0
    for c in W16._cands(cnf):
        for a, b in combinations(c, 2):
            if frozenset((-a, -b)) in cs:
                continue
            sa, sb = S(a), S(b)
            if sa == 'conflict' or sb == 'conflict' or -b in sa or -a in sb:
                continue
            total += 1
            if full_e.assumptions_conflict([a, b]):
                joint += 1
    return joint, total


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2038)
    rows = []
    for q, nu in ((3, 31), (5, 51)):
        for sat in (False, True):
            n = nu if not sat else nu - nu % q
            raw = split_count(rng, n, q, sat)
            for p, cnf in (('original', [tuple(c) for c in raw]), ('renamed', V88.rename([tuple(c) for c in raw], f'w38:{q}:{sat}'))):
                row = dict(set='split', q=q, n=n, truth=sat, presentation=p, clauses=len(cnf))
                row['full_groups'] = len(W19_FULL(cnf))
                row['closure_groups'] = len(W16.closure_groups(cnf))
                for tag, r in (('full', W8b.modq_blind), ('closure', closure_step), ('cdcl', V89.route)):
                    t = V89.safe_trial(cnf, sat, r)
                    row[tag] = t['answer'] is not None
                    row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                rows.append(row)
                print(json.dumps(row), flush=True)
    lost = [json.loads(l) for l in open('experiments/results/w19-modq-gate/run.jsonl')]
    lost = {x['name'] for x in lost if x['group'] == 'control' and x['w8b'] and not x['closure']}
    for g, p, n, raw, t in W8b.items():
        if g == 'control' and n in lost:
            j, tot = joint_pairs([tuple(c) for c in raw])
            rows.append(dict(set='w19_lost_control', name=n, joint_pairs=j, open_pairs_after_closure=tot))
            print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
