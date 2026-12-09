"""V109: held-out test for the mod-q certificate under encoded at-most-one and noise.

Count_q (q = 3, 5) on random q-uniform block families with the per-element
at-most-one given by Sinz (k = 1), a ladder, or commanders (V98's encoders),
plus noise: r random 3-clauses per element over the block variables (r = 0,
1); UNSAT when q does not divide n (adding clauses keeps UNSAT); SAT controls
with a planted partition (q | n) whose noise clauses are resampled until the
planted assignment satisfies them; renamed copies. Frozen before inspection
(seed 20261309).
Certificate: `eo_modq` with exclusions derived by unit propagation (V100's
RUP pre-pass; the verifier re-derives them, "rup_exclusions": true); groups =
pre-pass groups plus unit clauses; elimination mod q (V101 / V104).
Comparators: V101 / V104 without the pre-pass, V67 dispatch with V89 CDCL.

Run from the repository root:
  python3 -m experiments.claude_v109_modq_heldout --freeze   (once; commit)
  python3 -m experiments.claude_v109_modq_heldout
Written by Opus (Claude Opus 5.5) for todo.md task V109.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v98_parity_heldout as V98
import experiments.claude_v100_emit_parity as V100
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/claude-v109-modq-heldout')
MANIFEST = OUT / 'manifest.json'
SEED = 20261309


def instance(rng, n, q, amo, noise, sat):
    blocks, planted = set(), []
    if sat:
        perm = rng.sample(range(n), n)
        planted = [tuple(sorted(perm[i:i + q])) for i in range(0, n, q)]
        blocks |= set(planted)
    while len(blocks) < 2 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), q))))
    blocks = sorted(blocks)
    var = {b: i + 1 for i, b in enumerate(blocks)}
    raw = V98.eo_cnf([[var[b] for b in blocks if e in b] for e in range(n)], len(var), amo)
    model = {var[b] for b in planted}
    xs = list(range(1, len(var) + 1))
    for _ in range(noise * n):
        while True:
            cl = tuple(x if rng.random() < 0.5 else -x for x in rng.sample(xs, 3))
            if not sat or any((l > 0) == (abs(l) in model) for l in cl):
                raw.append(cl)
                break
    return raw


def instances():
    rng = random.Random(SEED)
    out = []
    for q, ns in ((3, (31, 61)), (5, (51, 101))):
        for amo in ('sinz', 'ladder', 'commander'):
            for noise in (0, 1):
                for n in ns:
                    out.append((f'q{q}_{amo}_noise{noise}', q, n, instance(rng, n, q, amo, noise, False), False))
                    m = n - n % q
                    out.append((f'q{q}_{amo}_noise{noise}_sat', q, m, instance(rng, m, q, amo, noise, True), True))
    base = list(out)
    for fam, q, n, raw, t in base:
        out.append((fam + '_renamed', q, n, V88.rename([tuple(c) for c in raw], f'109:{fam}:{n}'), t))
    return out


def find(cnf, q):
    gs = V100.prepass_groups(cnf) + list(dict.fromkeys(c for c in cnf if len(c) == 1))
    if not gs:
        return None
    saved = V101.Q
    V101.Q = q
    try:
        combo = V101.solve([V101.group_equation(g) for g in gs])
    finally:
        V101.Q = saved
    return None if combo is None else dict(q=q, rup_exclusions=True,
                                           groups=[[list(gs[i]), c] for i, c in sorted(combo.items())])


def check(cnf, cert):
    """In-run check: groups present, exclusions present or RUP, combination mod q."""
    import experiments.claude_v18_fast_rup as V18
    from itertools import combinations
    cs = {frozenset(c) for c in cnf}
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    q, acc, const = cert['q'], Counter(), 0
    for g, c in cert['groups']:
        if frozenset(g) not in cs:
            return False
        for a, b in combinations(g, 2):
            if frozenset((-a, -b)) not in cs and not e.rup((-a, -b)):
                return False
        for l in g:
            acc[abs(l)] = (acc[abs(l)] + c * (1 if l > 0 else -1)) % q
        const = (const + c * (1 - sum(l < 0 for l in g))) % q
    return not any(acc.values()) and const != 0


def make_route(q):
    def route(raw, work):
        cnf = [tuple(c) for c in raw]
        cert = find(cnf, q)
        if cert is None or not check(cnf, cert):
            return None, None
        work['step_v109_modq_rup'] += 1
        return False, None
    return route


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(family=f, q=q, n=n, truth=t, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for f, q, n, raw, t in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v67_ordered_certified as V67
    steps = [(t, V89.route if t == 'cdcl' else r) for t, r in V67.STEPS]

    def dispatch(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for _, r in steps:
            a, m = r(raw, work)
            if a is not None:
                return a, m
        return None, None
    man = json.loads(MANIFEST.read_text())['inputs']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, q, n, raw, truth), m in zip(instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(family=f, q=q, n=n, truth=truth, clauses=len(raw))
            for tag, r in (('v109', make_route(q)), ('plain', V104.make_route(q)), ('dispatch', dispatch)):
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for f in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == f]
        s[f] = {t: [int(r[t]) for r in g] for t in ('v109', 'plain', 'dispatch')} | dict(n=[r['n'] for r in g])
    u = [r for r in rows if not r['truth']]
    s['unsat_total'] = {t: sum(r[t] for r in u) for t in ('v109', 'plain', 'dispatch')} | dict(n=len(u))
    s['sat_certified'] = sum(r['v109'] or r['plain'] for r in rows if r['truth'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
