"""V101: the mod-3 counting principle and an exactly-one mod-q certificate.

Count_3(n): choose blocks (3-sets from a given family) so that every element
lies in exactly one chosen block. Unsatisfiable when n is not divisible by 3
(every chosen block covers 3 elements); hard for resolution. The parity
certificate (V96) does not apply (it argues mod 2).
Certificate `eo_modq` (q = 3): exactly-one groups (V96's detection: an
at-least-one clause plus all pairwise exclusions, and unit clauses as
one-literal groups; literal level, so a
negated literal ~x contributes -x and +1 to the constant). Each group gives
an integer equation sum(a_gb x_b) = 1 - neg_g that every model satisfies
exactly; a combination with coefficients c_g in Z_q whose variable
coefficients all vanish mod q but whose constant sum(c_g (1 - neg_g)) does not
is a contradiction. Search: Gaussian elimination mod q with combination
tracking. Check: groups present (as V96), recompute the combination mod q.
Families (truth by construction): complete 3-uniform hypergraphs on n = 7,
8, 10, 11, 13, 14, 16 elements (UNSAT) and n = 9, 12, 15 (SAT); random
3-uniform families with 3n blocks on n = 31, 61, 121, 199 (UNSAT) and with a
planted partition on n = 30, 60, 120, 198 (SAT); renamed copies.
Comparators: V96 (mod 2), V67's dispatch with V89 CDCL, V89 CDCL.

Run from the repository root: python3 -m experiments.claude_v101_count3
Written by Opus (Claude Opus 5.5) for todo.md task V101.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96

OUT = Path('experiments/results/claude-v101-count3')
Q = 3


def count_cnf(n, blocks):
    var = {b: i + 1 for i, b in enumerate(blocks)}
    raw = []
    for e in range(n):
        inc = [var[b] for b in blocks if e in b]
        raw.append(tuple(inc))
        raw += [(-a, -b) for a, b in combinations(inc, 2)]
    return raw


def complete(n):
    return count_cnf(n, list(combinations(range(n), 3)))


def random_family(rng, n, sat):
    blocks = set()
    if sat:
        perm = rng.sample(range(n), n)
        blocks |= {tuple(sorted(perm[i:i + 3])) for i in range(0, n, 3)}
    while len(blocks) < 3 * n:
        blocks.add(tuple(sorted(rng.sample(range(n), 3))))
    return count_cnf(n, sorted(blocks))


def group_equation(g):
    coef = {abs(l): (1 if l > 0 else -1) % Q for l in g}
    return coef, (1 - sum(l < 0 for l in g)) % Q


def solve(eqs):
    """Find c (mod Q) with sum c_g coef_g == 0 and sum c_g const_g != 0; return {g: c_g} or None."""
    pivots = {}                                   # var -> (row coef dict, const, combo dict)
    for gi, (coef, const) in enumerate(eqs):
        row, b, combo = dict(coef), const, {gi: 1}
        while True:
            v = next((x for x in row if x in pivots), None)
            if v is None:
                break
            prow, pb, pcombo = pivots[v]
            f = row[v] * pow(prow[v], Q - 2, Q) % Q
            for x, a in prow.items():
                nv = (row.get(x, 0) - f * a) % Q
                if nv:
                    row[x] = nv
                else:
                    row.pop(x, None)
            b = (b - f * pb) % Q
            for x, a in pcombo.items():
                nv = (combo.get(x, 0) - f * a) % Q
                if nv:
                    combo[x] = nv
                else:
                    combo.pop(x, None)
        if not row:
            if b:
                return combo
            continue
        pivots[next(iter(row))] = (row, b, combo)
    return None


def groups(cnf):
    """V96's exactly-one groups plus unit clauses (a one-literal group: the literal is true)."""
    return V96.groups(cnf) + list(dict.fromkeys(tuple(c) for c in cnf if len(c) == 1))


def find(cnf):
    gs = groups(cnf)
    if not gs:
        return None
    combo = solve([group_equation(g) for g in gs])
    return None if combo is None else dict(q=Q, groups=[[list(gs[i]), c] for i, c in sorted(combo.items())])


def check(cnf, cert):
    q = cert['q']
    cs = {frozenset(c) for c in cnf}
    acc, const = Counter(), 0
    for g, c in cert['groups']:
        if frozenset(g) not in cs or len({abs(l) for l in g}) != len(g):
            return False
        if any(frozenset((-a, -b)) not in cs for a, b in combinations(g, 2)):
            return False
        for l in g:
            acc[abs(l)] = (acc[abs(l)] + c * (1 if l > 0 else -1)) % q
        const = (const + c * (1 - sum(l < 0 for l in g))) % q
    return not any(acc.values()) and const != 0


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf)
    if cert is None or not check(cnf, cert):
        return None, None
    work['step_v101_eo_mod3'] += 1
    return False, None


def instances():
    rng = random.Random(101)
    out = [('complete', n, complete(n), n % 3 == 0) for n in (7, 8, 9, 10, 11, 12, 13, 14, 15, 16)]
    for n in (31, 61, 121, 199):
        out.append(('random', n, random_family(rng, n, False), False))
    for n in (30, 60, 120, 198):
        out.append(('random_sat', n, random_family(rng, n, True), True))
    base = list(out)
    for fam, n, raw, t in base:
        out.append((fam + '_renamed', n, V88.rename([tuple(c) for c in raw], f'101:{fam}:{n}'), t))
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
        for fam, n, raw, truth in instances():
            row = dict(family=fam, n=n, clauses=len(raw), truth=truth)
            for tag, r in (('v101', route), ('v96', V96.route), ('dispatch', dispatch), ('cdcl', V89.route)):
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
        s[fam] = dict(sizes=[r['n'] for r in g], truth=[r['truth'] for r in g],
                      **{t: [int(r[t]) for r in g] for t in ('v101', 'v96', 'dispatch', 'cdcl')})
    s['sat_certified'] = sum(r['v101'] or r['v96'] for r in rows if r['truth'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
