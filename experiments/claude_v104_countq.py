"""V104: Count_q at other moduli (q = 4, 5, 7).

Count_q(n): choose q-element blocks so that every element lies in exactly one
chosen block; unsatisfiable when q does not divide n. V101's certificate
(`eo_modq`) is sound for any modulus m >= 2: each exactly-one group is an
integer equation every model satisfies, so a combination whose variable
coefficients are all divisible by m forces its constant to be divisible by m.
Search: for prime q, V101's Gaussian elimination mod q; for composite q, the
all-ones combination of the element groups (every block counted q times,
constant n). q = 4 with n = 2 mod 4 is invisible mod 2 (n even) and Z_4 is
not a field.
Families (truth by construction): complete q-uniform hypergraphs (small n)
and random q-uniform families with 2n blocks; SAT controls with q | n (a
planted partition in the random ones); renamed copies.
Comparators: V101 at q = 3, V96 (mod 2), V67 dispatch with V89 CDCL.

Run from the repository root: python3 -m experiments.claude_v104_countq
Written by Opus (Claude Opus 5.5) for todo.md task V104.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96
import experiments.claude_v101_count3 as V101

OUT = Path('experiments/results/claude-v104-countq')


def is_prime(q):
    return q >= 2 and all(q % p for p in range(2, int(q ** 0.5) + 1))


def random_family(rng, n, q, sat):
    blocks = set()
    if sat:
        perm = rng.sample(range(n), n)
        blocks |= {tuple(sorted(perm[i:i + q])) for i in range(0, n, q)}
    while len(blocks) < 2 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), q))))
    return V101.count_cnf(n, sorted(blocks))


def find_q(cnf, q):
    gs = V101.groups(cnf)
    if not gs:
        return None
    if is_prime(q):
        saved = V101.Q
        V101.Q = q
        try:
            combo = V101.solve([V101.group_equation(g) for g in gs])
        finally:
            V101.Q = saved
        return None if combo is None else dict(q=q, groups=[[list(gs[i]), c] for i, c in sorted(combo.items())])
    sign = Counter(l for g in gs for l in g)       # a 2-block element yields (a v b) and (-a v -b): both are
    keep = set()                                   # exactly-one groups; keep the version whose signs agree
    for g in gs:                                   # with the variables' majority sign over all groups
        neg = tuple(-l for l in g)
        if frozenset(neg) in {frozenset(h) for h in gs}:
            if sum(sign[l] for l in g) < sum(sign[l] for l in neg):
                continue
        keep.add(g)
    occurrences = [c for c in cnf if c in keep]    # every occurrence: identical clauses of elements count once each
    cert = dict(q=q, groups=[[list(g), 1] for g in occurrences])
    return cert if V101.check(cnf, cert) else None


def make_route(q):
    def route(raw, work):
        cnf = [tuple(c) for c in raw]
        cert = find_q(cnf, q)
        if cert is None or not V101.check(cnf, cert):
            return None, None
        work[f'step_v104_mod{q}'] += 1
        return False, None
    return route


def instances():
    rng = random.Random(104)
    out = []
    for q, ns in ((4, (6, 7, 8, 9, 10, 12)), (5, (7, 8, 9, 10, 11)), (7, (8, 9, 10))):
        for n in ns:
            out.append((f'complete_q{q}', q, n, V101.count_cnf(n, list(combinations(range(n), q))), n % q == 0))
    for q, ns in ((4, (42, 82, 162)), (5, (51, 101, 201)), (7, (71, 141))):
        for n in ns:
            out.append((f'random_q{q}', q, n, random_family(rng, n, q, False), False))
            m = n - n % q
            out.append((f'random_q{q}_sat', q, m, random_family(rng, m, q, True), True))
    base = list(out)
    for fam, q, n, raw, t in base:
        out.append((fam + '_renamed', q, n, V88.rename([tuple(c) for c in raw], f'104:{fam}:{n}'), t))
    return out


def main():
    import experiments.claude_v67_ordered_certified as V67
    OUT.mkdir(parents=True, exist_ok=True)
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
        for fam, q, n, raw, truth in instances():
            row = dict(family=fam, q=q, n=n, clauses=len(raw), truth=truth)
            for tag, r in (('v104', make_route(q)), ('mod3', V101.route), ('mod2', V96.route), ('dispatch', dispatch)):
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        s[fam] = dict(n=[r['n'] for r in g], truth=[r['truth'] for r in g],
                      **{t: [int(r[t]) for r in g] for t in ('v104', 'mod3', 'mod2', 'dispatch')})
    s['sat_certified'] = sum(r['v104'] or r['mod3'] or r['mod2'] for r in rows if r['truth'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
