"""K28-02: the 08:00 review's uniform lower bound for the prefixes A_d and B_d, and two-symbol trees for each family.

A_d = all 2^d full clauses on x1..xd with (x1), (-x1); B_d = the same full clauses with S_i = (-x1 | ... | -x(i-1) | xi)
for 1 <= i < d. Only premises; the final line [] is kept separate (the prefix is the premise set).

  counts     for d = 2..8, the review's count argument computed from exclusion sets: the conflict counts K >= N/2 of
             lowest mixed nodes (a full leaf joined with a nonempty set of special premises), the largest count of
             such a node without (x1) in B_d, and the resulting forced values for A_d and B_d; disjoint exactly for d >= 3.
  shared     for d = 2, 3, exhaustive over all binary singleton-leaf trees and all permitted exposures (the
             K28-01 dynamic program): each prefix alone admits two classes per arity; both together (one
             interpretation for the two prefixes) need three at d = 3 and admit two at d = 2.
  trees      for d = 3..6, explicit trees whose every node table equals the named reference table:
             A_d: join (x1), (-x1), then add the full clauses one at a time: clause C and constant conflict B only;
             B_d: join S_1, ..., S_(d-1) in order, then the full clauses except (-x1 | ... | -xd), which is joined
             last at the root: clause C and all-forced F only.

Writes experiments/results/k28-02-ab/ab.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_k28_01_single import cube, options, dp, tab, cls, capok

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/k28-02-ab'


def specials(name, d):
    if name == 'A':
        return [(1,), (-1,)]
    return [tuple([-j for j in range(1, i)] + [i]) for i in range(1, d)]


def prefix(name, d):
    return cube(d) + specials(name, d)


def excl(c, d):
    return frozenset(i for i, p in enumerate(itertools.product((False, True), repeat=d))
                     if all((l > 0) != p[abs(l) - 1] for l in c))


def counts(d):
    N = 2 ** d
    out = {}
    for name in 'AB':
        sp = specials(name, d)
        full = [excl(c, d) for c in cube(d)]
        low, without_u = set(), 0
        if N // 2 <= 2:
            low.add(2)  # two full leaves
        for k in range(1, len(sp) + 1):
            for Q in itertools.combinations(sp, k):
                e = frozenset().union(*(excl(c, d) for c in Q))
                for f in full:
                    K = len(e | f)
                    if (1,) not in Q:
                        without_u = max(without_u, K)
                    if K >= N // 2:
                        low.add(K)
        out[name] = dict(lowest=sorted(low), max_without_x1=without_u)
    # A: any common count is a lowest-node count. B: every lowest node holds (x1) when its count without (x1) stays
    # below N/2, so one child of the full clauses' common ancestor is a single full leaf and K = N - 1.
    a = set(out['A']['lowest'])
    b_forced = out['B']['max_without_x1'] < N // 2
    b = {N - 1} & set(out['B']['lowest']) if b_forced else set(out['B']['lowest'])
    return dict(d=d, N=N, A=out['A'], B=out['B'], B_forced_to_N_minus_1=b_forced, A_values=sorted(a),
                B_values=sorted(b), disjoint=not (a & b))


def shared(d):
    tops = {}
    for name in 'AB':
        R = prefix(name, d)
        assert check_rup([list(c) for c in R], [[]])[0]
        opt = options(R)
        tops[name] = dict(two=dp(R, {None: 2}, opt), three=dp(R, {None: 3}, opt))
    pair = lambda k: any(capok(a | b, {None: k}) for a in tops['A'][f'two' if k == 2 else 'three']
                         for b in tops['B']['two' if k == 2 else 'three'])
    return dict(d=d, A_alone_two=bool(tops['A']['two']), B_alone_two=bool(tops['B']['two']),
                together_two=pair(2), together_three=pair(3))


def tree(name, d):
    """Nodes of the explicit tree as (records, exposed variables, reference clauses for the table)."""
    R = prefix(name, d)
    allv = list(range(1, d + 1))
    nodes = [([c], sorted({abs(l) for l in c}), [c]) for c in R]  # leaves expose their support: clause C
    if name == 'A':
        cur = [(1,), (-1,)]
        nodes.append((list(cur), [1], [()]))
        for c in cube(d):
            cur = cur + [c]
            xs = allv if len(cur) < len(R) else []
            nodes.append((list(cur), xs, [()]))
    else:
        sp = specials(name, d)
        cur = [sp[0]]
        for c in sp[1:]:
            cur = cur + [c]
            xs = sorted({abs(l) for r in cur for l in r})
            nodes.append((list(cur), xs, [(x,) for x in xs]))
        kappa = tuple(-x for x in allv)
        rest = [c for c in cube(d) if c != kappa]
        rho = tuple([-x for x in allv[:-1]] + [d])
        for c in [rho] + [c for c in rest if c != rho]:
            cur = cur + [c]
            nodes.append((list(cur), allv, [(x,) for x in allv]))
        nodes.append((cur + [kappa], [], [()]))
    return R, nodes


def check_tree(name, d):
    R, nodes = tree(name, d)
    assert len(nodes) == 2 * len(R) - 1 and sorted(nodes[-1][0]) == sorted(R)
    sets = [frozenset(n[0]) for n in nodes]
    # laminar, binary: every internal node is the previous node plus one leaf (or the first join of two leaves)
    for recs, xs, ref in nodes:
        out = {abs(l) for c in R if c not in recs for l in c}
        sup = {abs(l) for c in recs for l in c}
        assert out & sup <= set(xs) <= sup
        assert tab(recs, xs) == tab(ref, xs), (name, d, recs, xs)
    # at arity 0 the constant conflict is the empty clause C_0 (the review: C at arity zero)
    kinds = sorted({('C' if len(n[0]) == 1 or not n[1] else ('B' if n[2] == [()] else 'F'), len(n[1])) for n in nodes})
    out = dict(d=d, nodes=len(nodes), kinds=[f'{k}{a}' for k, a in kinds])
    if d == 3:
        per = {}
        for recs, xs, _ in nodes:
            per.setdefault(len(xs), set()).add(cls(recs, xs))
        out['classes_per_arity'] = {str(a): len(v) for a, v in sorted(per.items())}
        assert max(len(v) for v in per.values()) <= 2
    return out


def main():
    cnt = [counts(d) for d in range(2, 9)]
    sh = [shared(d) for d in (2, 3)]
    trees = {name: [check_tree(name, d) for d in range(3, 7)] for name in 'AB'}
    sym = {name: sorted({k[0] for t in trees[name] for k in t['kinds']}) for name in 'AB'}
    out = dict(counts=cnt, shared=sh, trees=trees, symbols=sym)
    ok = (all(r['disjoint'] == (r['d'] >= 3) for r in cnt)
          and all(r['B_forced_to_N_minus_1'] for r in cnt if r['d'] >= 3)
          and sh[1] == dict(d=3, A_alone_two=True, B_alone_two=True, together_two=False, together_three=True)
          and sh[0]['together_two'] and sym == {'A': ['B', 'C'], 'B': ['C', 'F']})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ab.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(counts=[(r['d'], r['A_values'], r['B_values']) for r in cnt], shared=sh, symbols=sym)))
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
