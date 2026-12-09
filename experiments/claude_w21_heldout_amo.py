"""W21: held-out at-most-one encodings for W8b's blind eo_modq.

W8b's strongest result: fresh held-out encoded mod-q 24 -> 36 / 40 (Sinz,
ladder, commander at-most-one). New encodings never used by V98 / V109 / W8b:
  binary    log encoding: ceil(log2 m) fresh bits; x_i -> each bit of i's
            binary code (clauses (-x_i v +-b_j)); every pair of literals
            differs in some bit, so unit propagation from {x_i, x_k}
            conflicts
  product   2-D product encoding: x_i at grid cell (r, c) of a
            ceil(sqrt m)-wide grid; fresh row and column variables;
            x_i -> row_r, x_i -> col_c; pairwise at-most-one on rows and on
            columns (x_i, x_k share a row or a column only if they differ
            in the other, so propagation conflicts in both cases)
  bimander  groups of 2 literals, pairwise inside each group, and a
            binary encoding over the groups (Hölldobler-Nguyen style)
Instances: Count_q (V109's block generator: 2n random q-blocks, element
groups = blocks containing the element), q = 3, 5, 7; n = 41 / 61 / 71
(UNSAT: q does not divide n) and SAT siblings (planted partition at the
largest multiple of q below n); noise 0 / 1 (V109's random 3-clauses kept
satisfied by the plant); renamed copies (seed 'w21:'). Frozen before any
run. Arm: W8b's frozen route (route-file hashes asserted); comparator:
V109's step given q.

Run from the repository root:
  python3 -m experiments.claude_w21_heldout_amo --freeze   (once; commit)
  python3 -m experiments.claude_w21_heldout_amo
Written by Opus (Claude Opus 5.5) for todo.md task W21.
"""
from collections import Counter
from itertools import combinations
import json
import math
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w21-heldout-amo')
MANIFEST = OUT / 'manifest.json'


def amo_binary(vs, fresh):
    k = max(1, math.ceil(math.log2(len(vs))))
    bits = [fresh() for _ in range(k)]
    return [(-x, b if (i >> j) & 1 else -b) for i, x in enumerate(vs) for j, b in enumerate(bits)]


def amo_product(vs, fresh):
    w = max(1, math.ceil(math.sqrt(len(vs))))
    h = math.ceil(len(vs) / w)
    rows = [fresh() for _ in range(h)]
    cols = [fresh() for _ in range(w)]
    out = []
    for i, x in enumerate(vs):
        out += [(-x, rows[i // w]), (-x, cols[i % w])]
    out += [(-a, -b) for a, b in combinations(rows, 2)]
    out += [(-a, -b) for a, b in combinations(cols, 2)]
    return out


def amo_bimander(vs, fresh):
    groups = [vs[i:i + 2] for i in range(0, len(vs), 2)]
    out = [(-a, -b) for g in groups for a, b in combinations(g, 2)]
    k = max(1, math.ceil(math.log2(len(groups)))) if len(groups) > 1 else 0
    bits = [fresh() for _ in range(k)]
    for gi, g in enumerate(groups):
        for x in g:
            out += [(-x, b if (gi >> j) & 1 else -b) for j, b in enumerate(bits)]
    return out


ENC = dict(binary=amo_binary, product=amo_product, bimander=amo_bimander)


def instance(rng, n, q, enc, noise, sat):
    blocks, planted = set(), []
    if sat:
        perm = rng.sample(range(n), n)
        planted = [tuple(sorted(perm[i:i + q])) for i in range(0, n, q)]
        blocks |= set(planted)
    while len(blocks) < 2 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), q))))
    blocks = sorted(blocks)
    var = {b: i + 1 for i, b in enumerate(blocks)}
    fresh = V62.Fresh(len(var))
    raw = []
    for e in range(n):
        vs = [var[b] for b in blocks if e in b]
        raw.append(tuple(vs))
        raw += ENC[enc](vs, fresh)
    model = {var[b] for b in planted}
    xs = list(range(1, len(var) + 1))
    for _ in range(noise * n):
        while True:
            cl = tuple(x if rng.random() < 0.5 else -x for x in rng.sample(xs, 3))
            if not sat or any((l > 0) == (abs(l) in model) for l in cl):
                raw.append(cl)
                break
    return raw


def items():
    rng = random.Random(20261221)
    out = []
    for q, n in ((3, 41), (5, 61), (7, 71)):
        for enc in ENC:
            for noise in (0, 1):
                out.append((f'q{q}_{enc}_noise{noise}', q, n, False, instance(rng, n, q, enc, noise, False)))
                m = n - n % q
                out.append((f'q{q}_{enc}_noise{noise}_sat', q, m, True, instance(rng, m, q, enc, noise, True)))
    base = list(out)
    for f, q, n, t, raw in base:
        out.append((f + '_renamed', q, n, t, V88.rename([tuple(c) for c in raw], f'w21:{f}:{n}')))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    w8b = json.loads(W8b.MANIFEST.read_text())['route_files']
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, route_files=w8b,
        generator_hash=U.file_hash('experiments/claude_w21_heldout_amo.py'),
        inputs=[dict(family=f, q=q, n=n, truth=t, clauses=len(raw),
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for f, q, n, t, raw in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after W8b froze it'
    xs = items()
    assert [x[0] for x in xs] == [m['family'] for m in man['inputs']]
    rows = []
    for (f, q, n, t, raw), m in zip(xs, man['inputs']):
        cnf = [tuple(c) for c in raw]
        assert source_hash(R.physical_normalize(cnf, Counter())) == m['sha256']
        row = dict(family=f, q=q, n=n, truth=t, clauses=len(raw))
        for tag, r in (('w8b', W8b.route), ('given_q', V109.make_route(q))):
            tr = V89.safe_trial(cnf, t, r)
            row[tag] = tr['answer'] is not None
            row[f'{tag}_cpu'] = round(tr['cpu_seconds'], 3)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = {}
    for enc in ENC:
        for q in (3, 5, 7):
            for t in (False, True):
                g = [r for r in rows if f'_{enc}_' in r['family'] and r['q'] == q and r['truth'] == t]
                s[f'{enc}|q{q}|{"SAT" if t else "UNSAT"}'] = dict(n=len(g), w8b=sum(r['w8b'] for r in g),
                                                                    given_q=sum(r['given_q'] for r in g),
                                                                    cpu_w8b=round(sum(r['w8b_cpu'] for r in g), 1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
