"""W59: held-out test of cap4s (W54).

Frozen before any run. Real UNSAT Count_q, q = 3, 5, 7, n = 101, 202
(q does not divide n): V109's generator for Sinz / ladder / commander
at-most-one (seed 20261259), W21's for binary / product (seed 20261260);
instances regenerated until every element is covered (W45). Each real
instance appears plain and with 1-7 satisfiable Count_3 decoys (W51's
generator, n' a random multiple of 3 in [30, 600], seed 20261261) on fresh
variables, decoy clauses placed before or after the real ones at random;
the rank of the real component among W53's components (smallest first) is
recorded. SAT siblings (n - n mod q, same decoys). Original and renamed.
Arms (W8b's route, 4 s blind step slice, 10 CPU s, trial()):
  sequential  W39's step (no per-component split)
  component   W53's step (every component)
  cap4s       W54's step, at most 4 components with a candidate, smallest first

Run from the repository root:
  python3 -m experiments.claude_w59_cap4s_heldout --freeze   (once; commit)
  python3 -m experiments.claude_w59_cap4s_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W59.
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
import experiments.claude_v101_count3 as V101
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w16_bounded_prepass as W16
import experiments.claude_w21_heldout_amo as W21
import experiments.claude_w39_candidate_budget as W39
import experiments.claude_w45_sequential_heldout as W45
import experiments.claude_w51_sequential_control as W51
import experiments.claude_w53_component_elimination as W53
import experiments.claude_w54_component_cap as W54
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w59-cap4s-heldout')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = json.loads(W8b.MANIFEST.read_text())['route_files'] | {
    p: None for p in ('experiments/claude_w16_bounded_prepass.py', 'experiments/claude_w39_candidate_budget.py',
                      'experiments/claude_w53_component_elimination.py', 'experiments/claude_w54_component_cap.py',
                      'experiments/claude_w51_sequential_control.py', 'experiments/claude_w59_cap4s_heldout.py')}
ARMS = ('sequential', 'component', 'cap4s')


def route(arm):
    if arm == 'sequential':
        return W39.route_for('sequential')
    if arm == 'component':
        return W53.route_for('component')
    return W54.route_for(4, False)


def real_rank(cnf):
    gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + W16.closure_groups(cnf) +
                            [c for c in cnf if len(c) == 1]))
    comps = [c for c in W53.components(gs) if W8b.modq_candidates([g for g in c if len(g) >= 2])]
    return comps, len(comps)


def with_decoys(rng, raw):
    top = max(abs(l) for c in raw for l in c)
    before, after, sizes = [], [], []
    for _ in range(rng.randint(1, 7)):
        nd = 3 * rng.randint(10, 200)
        d = W51.decoy(rng, nd, top)
        top = max(abs(l) for c in d for l in c)
        (before if rng.random() < 0.5 else after).extend(d)
        sizes.append(nd)
    return before + [tuple(c) for c in raw] + after, sizes


def items():
    base = []
    for seed, gen, encs in ((20261259, V109.instance, ('sinz', 'ladder', 'commander')),
                            (20261260, W21.instance, ('binary', 'product'))):
        rng = random.Random(seed)
        for q in (3, 5, 7):
            for n in (101, 202):
                for enc in encs:
                    for sat in (False, True):
                        m = n if not sat else n - n % q
                        base.append((f'q{q}_{enc}', q, m, sat, W45.covered(lambda: gen(rng, m, q, enc, 0, sat))))
    rng = random.Random(20261261)
    out = []
    for f, q, m, sat, raw in base:
        raw = [tuple(c) for c in raw]
        dec, sizes = with_decoys(rng, raw)
        for kind, cnf, sz in (('plain', raw, []), ('decoys', dec, sizes)):
            out.append((f, q, m, sat, kind, sz, 'original', cnf))
            out.append((f, q, m, sat, kind, sz, 'renamed', V88.rename(cnf, f'w59:{f}:{m}:{sat}:{kind}')))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), arms=ARMS, route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(family=f, q=q, n=m, truth=sat, kind=k, decoy_sizes=sz, presentation=p, clauses=len(raw),
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for f, q, m, sat, k, sz, p, raw in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert len(xs) == len(man['inputs'])
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, q, m, sat, k, sz, p, raw), mi in zip(xs, man['inputs']):
            cnf = [tuple(c) for c in raw]
            assert source_hash(R.physical_normalize(cnf, Counter())) == mi['sha256']
            comps, ncand = real_rank(cnf)
            if k == 'plain' and p == 'original':   # items() order: plain original first; decoys are shifted above it
                top_real = max(abs(l) for c in cnf for l in c)
            if p == 'original':                     # a renamed copy keeps its original's rank
                rank = next((i + 1 for i, c in enumerate(comps) if all(abs(l) <= top_real for g in c for l in g)), None)
            row = dict(family=f, q=q, n=m, truth=sat, kind=k, decoy_sizes=sz, presentation=p, candidate_components=ncand,
                       component_sizes=[len(c) for c in comps], real_rank=rank)
            for a in ARMS:
                t = V89.safe_trial(cnf, sat, route(a))
                row[a] = t['answer'] is not None
                row[f'{a}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{a}_step'] = next((x[8:] for x in t['work'] if x.startswith('step_w8_')), None)
                row[f'{a}_wrong'] = t['answer'] is not None and t['answer'] != sat
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for sat in (False, True):
        for k in ('plain', 'decoys'):
            g = [r for r in rows if r['truth'] == sat and r['kind'] == k]
            s[f'{"SAT" if sat else "UNSAT"}|{k}'] = dict(
                n=len(g), **{a: dict(decided=sum(r[a] for r in g), cpu=round(sum(r[f'{a}_cpu'] for r in g), 1),
                                     over5=sum(r[f'{a}_cpu'] > 5 for r in g),
                                     modq=sum(r[a] and r[f'{a}_step'] == 'eo_modq_blind' for r in g)) for a in ARMS})
    u = [r for r in rows if r['truth'] is False and r['kind'] == 'decoys']
    s['UNSAT_decoys_by_candidate_components'] = {
        f'{lo}-{hi}': {a: f'{sum(r[a] for r in u if lo <= r["candidate_components"] <= hi)} / '
                          f'{sum(lo <= r["candidate_components"] <= hi for r in u)}' for a in ARMS}
        for lo, hi in ((1, 4), (5, 8))}
    s['UNSAT_decoys_by_real_rank'] = {
        lab: {a: f'{sum(r[a] for r in u if ok(r["real_rank"]))} / {sum(bool(ok(r["real_rank"])) for r in u)}' for a in ARMS}
        for lab, ok in (('1-4', lambda x: x is not None and x <= 4), ('5+', lambda x: x is not None and x > 4),
                        ('none', lambda x: x is None))}
    s['UNSAT_by_encoding'] = {e: {a: sum(r[a] for r in rows if r['truth'] is False and r['family'].endswith(e)) for a in ARMS}
                              for e in ('sinz', 'ladder', 'commander', 'binary', 'product')}
    s['wrong'] = sum(r[f'{a}_wrong'] for r in rows for a in ARMS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
