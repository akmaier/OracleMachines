"""V98: held-out test for the parity certificate (V96).

V96 reads exactly-one groups (an at-least-one clause plus all pairwise
exclusions) as GF(2) equations. Held-out families, frozen before inspection
(seed 20261298), truth by construction:
  K_m with at-most-one encoded by Sinz (k = 1), ladder, or commander
      (groups of 3, pairwise inside, commander per group, pairwise over
      commanders) -- m odd UNSAT, m even SAT controls; the at-least-one
      clause stays, but exclusions are no longer clauses;
  exact4_n  exact cover of an odd universe of n elements by blocks of size 4
      (each element exactly once, pairwise at-most-one): UNSAT by parity
      (every block covers an even number of elements); Hall does not apply;
      even-n SAT controls contain a planted partition;
  renamed copies of all (random signed renaming).
Routes: V96; V96 with a RUP pre-pass (pairwise exclusions of each candidate
group's literals derived by unit propagation, V18 -- the certificate then
needs the derived exclusions, which a verifier would re-derive by RUP as in
`lit_counting`); V67's dispatch with V89's CDCL. 10 CPU s each.

Run from the repository root:
  python3 -m experiments.claude_v98_parity_heldout --freeze   (once; commit)
  python3 -m experiments.claude_v98_parity_heldout
Written by Opus (Claude Opus 5.5) for todo.md task V98.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/claude-v98-parity-heldout')
MANIFEST = OUT / 'manifest.json'
SEED = 20261298


def amo_ladder(vs, fresh):
    if len(vs) <= 1:
        return []
    y = [fresh() for _ in range(len(vs) - 1)]
    out = []
    for i, x in enumerate(vs[:-1]):
        out.append((-x, y[i]))
        if i + 1 < len(y):
            out.append((-y[i], y[i + 1]))
        out.append((-y[i], -vs[i + 1]))
    return out


def amo_commander(vs, fresh):
    if len(vs) <= 3:
        return [(-a, -b) for a, b in combinations(vs, 2)]
    out, cs = [], []
    for i in range(0, len(vs), 3):
        g = vs[i:i + 3]
        c = fresh()
        out += [(-a, -b) for a, b in combinations(g, 2)] + [(-x, c) for x in g]
        cs.append(c)
    return out + [(-a, -b) for a, b in combinations(cs, 2)]


def eo_cnf(groups_of, nvars, amo):
    fresh = V62.Fresh(nvars)
    raw = []
    for vs in groups_of:
        raw.append(tuple(vs))
        if amo == 'pairwise':
            raw += [(-a, -b) for a, b in combinations(vs, 2)]
        elif amo == 'sinz':
            raw += V62.enc_sinz(list(vs), 1, fresh)
        elif amo == 'ladder':
            raw += amo_ladder(list(vs), fresh)
        else:
            raw += amo_commander(list(vs), fresh)
    return raw


def matching(m, amo):
    edges = list(combinations(range(m), 2))
    var = {e: i + 1 for i, e in enumerate(edges)}
    return eo_cnf([[var[e] for e in edges if v in e] for v in range(m)], len(var), amo)


def exact4(rng, n, sat):
    blocks = set()
    if sat:
        perm = rng.sample(range(n), n)
        blocks |= {tuple(sorted(perm[i:i + 4])) for i in range(0, n, 4)}
    while len(blocks) < 3 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), 4))))
    blocks = sorted(blocks)
    var = {b: i + 1 for i, b in enumerate(blocks)}
    return eo_cnf([[var[b] for b in blocks if e in b] for e in range(n)], len(var), 'pairwise')


def instances():
    rng = random.Random(SEED)
    out = []
    for amo in ('sinz', 'ladder', 'commander'):
        for m in (7, 9, 13, 17, 21):
            out.append((f'match_{amo}', m, matching(m, amo), False))
            out.append((f'match_{amo}_sat', m + 1, matching(m + 1, amo), True))
    for n in (21, 41, 81, 161):
        out.append(('exact4', n, exact4(rng, n, False), False))
        out.append(('exact4_sat', n + 3, exact4(rng, n + 3, True), True))     # n + 3 divisible by 4
    base = list(out)
    for fam, m, raw, t in base:
        out.append((fam + '_renamed', m, V88.rename([tuple(c) for c in raw], f'98:{fam}:{m}'), t))
    return out


def prepass_route(raw, work):
    """V96 with exclusions derived by unit propagation for every candidate group."""
    cnf = [tuple(c) for c in raw]
    cs = {frozenset(c) for c in cnf}
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    gs = []
    for c in cnf:
        if len(c) < 2 or len({abs(l) for l in c}) != len(c) or len(c) > 40:
            continue
        if all(frozenset((-a, -b)) in cs or e.assumptions_conflict([a, b]) for a, b in combinations(c, 2)):
            gs.append(tuple(c))
    gs = list(dict.fromkeys(gs))
    if not gs:
        return None, None
    sel = V40.solve([V96.equation(g) for g in gs])
    if sel is None:
        return None, None
    acc, rhs = Counter(), 0                       # in-run check of the parity sum (exclusions by RUP above)
    for i in sel:
        vs, b = V96.equation(gs[i])
        for v in vs:
            acc[v] ^= 1
        rhs ^= b
    if any(acc.values()) or rhs != 1:
        return None, None
    work['step_v98_eo_xor_rup'] += 1
    return False, None


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(family=f, m=m, truth=t, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for f, m, raw, t in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v67_ordered_certified as V67
    man = json.loads(MANIFEST.read_text())['inputs']
    steps = [(t, V89.route if t == 'cdcl' else r) for t, r in V67.STEPS]

    def dispatch(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for _, r in steps:
            a, m = r(raw, work)
            if a is not None:
                return a, m
        return None, None
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, m, raw, truth), mm in zip(instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == mm['sha256']
            row = dict(family=f, m=m, truth=truth, clauses=len(raw))
            for tag, r in (('v96', V96.route), ('prepass', prepass_route), ('dispatch', dispatch)):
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
        s[f] = dict(sizes=[r['m'] for r in g], **{t: [int(r[t]) for r in g] for t in ('v96', 'prepass', 'dispatch')})
    s['sat_certified'] = {t: sum(r[t] for r in rows if r['truth'] and t != 'dispatch') for t in ('v96', 'prepass')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
