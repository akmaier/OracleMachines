"""W45: held-out test of sequential candidate budgeting (W39).

Frozen before any run: W8b's route with the blind eo_modq step replaced by
W39's step (closure pre-pass) under the 'sequential' policy; comparators:
the same with 'equal' (W8b's policy), and 'sequential' with the step's slice
raised from 4 s to 6 s (other slices unchanged). Inputs never used:
encoded Count_q, n = 151, 251, 301 (UNSAT: q does not divide n) and SAT
siblings; q = 3, 5, 7; at-most-one Sinz / ladder / commander (V109's
generator, seed 20261245) and binary / product (W21's, seed 20261246);
noise 0; renamed copies; instances regenerated until every element is
covered by some block. 10 CPU s per arm, trial().

Run from the repository root:
  python3 -m experiments.claude_w45_sequential_heldout --freeze   (once; commit)
  python3 -m experiments.claude_w45_sequential_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W45.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w21_heldout_amo as W21
import experiments.claude_w39_candidate_budget as W39
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w45-sequential-heldout')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = json.loads(W8b.MANIFEST.read_text())['route_files'] | {
    p: None for p in ('experiments/claude_w16_bounded_prepass.py', 'experiments/claude_w39_candidate_budget.py',
                      'experiments/claude_w45_sequential_heldout.py')}


def route_with(policy, slice_seconds):
    step = W39.make_step(policy)

    def route(raw, work):
        import experiments.claude_v105_tseitin_mod3 as V105
        import experiments.claude_v118_fast_local as V118
        saved = V105.allowed_tuples
        V105.allowed_tuples = V118.fast_allowed
        try:
            for name, r, budget in W8b.steps():
                if name == 'eo_modq_blind':
                    r, budget = step, slice_seconds
                if budget is None:
                    a, m = r(raw, work)
                else:
                    res = V93.run_slice(lambda: r(raw, work), budget)
                    a, m = res if res is not None else (None, None)
                if a is not None:
                    work[f'step_w8_{name}'] += 1
                    return a, m
            return None, None
        except V93.Slice:
            work['w45_slice_race'] += 1
            return None, None
        finally:
            V105.allowed_tuples = saved
    return route


ARMS = (('equal', 'equal', 4.0), ('sequential', 'sequential', 4.0), ('sequential6', 'sequential', 6.0))


def covered(make):
    """Regenerate until every element lies in some block (an uncovered element gives an empty clause in V109's
    generator -- trivially UNSAT -- and a log2(0) in W21's binary encoder)."""
    while True:
        try:
            raw = make()
        except ValueError:
            continue
        if all(len(c) for c in raw):
            return raw


def items():
    out = []
    rng = random.Random(20261245)
    base = []
    for q in (3, 5, 7):
        for n in (151, 251, 301):
            for amo in ('sinz', 'ladder', 'commander'):
                for sat in (False, True):
                    m = n if not sat else n - n % q
                    base.append((f'q{q}_{amo}', q, m, sat, covered(lambda: V109.instance(rng, m, q, amo, 0, sat))))
    rng = random.Random(20261246)
    for q in (3, 5, 7):
        for n in (151, 251, 301):
            for amo in ('binary', 'product'):
                for sat in (False, True):
                    m = n if not sat else n - n % q
                    base.append((f'q{q}_{amo}', q, m, sat, covered(lambda: W21.instance(rng, m, q, amo, 0, sat))))
    for f, q, m, sat, raw in base:
        out.append((f, q, m, sat, 'original', raw))
        out.append((f, q, m, sat, 'renamed', V88.rename([tuple(c) for c in raw], f'w45:{f}:{m}:{sat}')))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), arms=ARMS, route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(family=f, q=q, n=m, truth=sat, presentation=p, clauses=len(raw),
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for f, q, m, sat, p, raw in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert len(xs) == len(man['inputs'])
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for f, q, m, sat, p, raw in xs:
            cnf = [tuple(c) for c in raw]
            row = dict(family=f, q=q, n=m, truth=sat, presentation=p)
            for tag, pol, sl in ARMS:
                t = V89.safe_trial(cnf, sat, route_with(pol, sl))
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for sat in (False, True):
        g = [r for r in rows if r['truth'] == sat]
        s['SAT' if sat else 'UNSAT'] = dict(n=len(g), **{a: sum(r[a] for r in g) for a, _, _ in ARMS},
                                            cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a, _, _ in ARMS})
    u = [r for r in rows if r['truth'] is False]
    s['UNSAT_by_q_n'] = {f'q{q}_n{n}': {a: sum(r[a] for r in u if r['q'] == q and abs(r['n'] - n) < 8) for a, _, _ in ARMS}
                         for q in (3, 5, 7) for n in (151, 251, 301)}
    s['UNSAT_by_encoding'] = {e: {a: sum(r[a] for r in u if r['family'].endswith(e)) for a, _, _ in ARMS}
                              for e in ('sinz', 'ladder', 'commander', 'binary', 'product')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
