"""W35: held-out test of the closure pre-pass (W19).

Frozen before any run: W8b's route with the blind eo_modq step's RUP
pre-pass replaced by W16's closure variant (W19's 'closure' arm), against
W8b's route unchanged. Inputs:
  * W21's 72 (binary / product / bimander at-most-one Count_q)
  * fresh encoded Count_q at larger n, seeds 20261235 / 20261236:
    q = 3, 5, 7; n = 101, 201 (UNSAT: q does not divide n) and SAT siblings;
    at-most-one by V98's Sinz / ladder / commander (V109's generator) and
    W21's binary / product; noise 0; renamed copies.
10 CPU s per arm per input, trial().

Run from the repository root:
  python3 -m experiments.claude_w35_closure_heldout --freeze   (once; commit)
  python3 -m experiments.claude_w35_closure_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W35.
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
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w19_modq_gate as W19
import experiments.claude_w21_heldout_amo as W21
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w35-closure-heldout')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = json.loads(W8b.MANIFEST.read_text())['route_files'] | {
    p: None for p in ('experiments/claude_w16_bounded_prepass.py', 'experiments/claude_w19_modq_gate.py',
                      'experiments/claude_w35_closure_heldout.py')}


def items():
    out = [('w21', f, f'{f}_{n}', raw, t) for f, q, n, t, raw in W21.items()]
    rng = random.Random(20261235)
    fresh = []
    for q in (3, 5, 7):
        for n in (101, 201):
            for amo in ('sinz', 'ladder', 'commander'):
                for sat in (False, True):
                    m = n if not sat else n - n % q
                    fresh.append((f'q{q}_{amo}', m, sat, V109.instance(rng, m, q, amo, 0, sat)))
    rng = random.Random(20261236)
    for q in (3, 5, 7):
        for n in (101, 201):
            for amo in ('binary', 'product'):
                for sat in (False, True):
                    m = n if not sat else n - n % q
                    fresh.append((f'q{q}_{amo}', m, sat, W21.instance(rng, m, q, amo, 0, sat)))
    for f, m, sat, raw in fresh:
        out.append(('fresh', f, f'{f}_{m}_{int(sat)}', raw, sat))
        out.append(('fresh', f + '_renamed', f'{f}_{m}_{int(sat)}_r', V88.rename([tuple(c) for c in raw], f'w35:{f}:{m}:{sat}'), sat))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(group=g, family=f, name=n, truth=t, clauses=len(raw),
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for g, f, n, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [n for _, _, n, _, _ in xs] == [m['name'] for m in man['inputs']]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, f, n, raw, t in xs:
            cnf = [tuple(c) for c in raw]
            row = dict(group=g, family=f, name=n, truth=t, clauses=len(cnf))
            for tag, r in (('w8b', W8b.route), ('closure', W19.route_for('closure'))):
                tr = V89.safe_trial(cnf, t, r)
                row[tag] = tr['answer'] is not None
                row[f'{tag}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in ('w21', 'fresh'):
        for t in (False, True):
            x = [r for r in rows if r['group'] == g and r['truth'] == t]
            s[f'{g}|{"SAT" if t else "UNSAT"}'] = dict(
                n=len(x), w8b=sum(r['w8b'] for r in x), closure=sum(r['closure'] for r in x),
                cpu=dict(w8b=round(sum(r['w8b_cpu'] for r in x), 1), closure=round(sum(r['closure_cpu'] for r in x), 1)),
                by_family={f: dict(w8b=sum(r['w8b'] for r in x if r['family'].split('_renamed')[0] == f),
                                   closure=sum(r['closure'] for r in x if r['family'].split('_renamed')[0] == f))
                           for f in sorted({r['family'].split('_renamed')[0] for r in x})})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
