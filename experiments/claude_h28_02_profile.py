"""H28-02: what the review's clause-count invariant separates and merges, under three identifications.

The invariant is profile(F, a) of the 00:00 review: the multiset of (width, number of true literals) over
the clauses of F, imported unchanged. For each family and size, the models are grouped by
  aut        the symmetry group of the full original (classes of the review),
  signs      unconstrained sign changes of the assignment alone (one class),
  fixed_X    the subgroup of Aut(F) fixing an interface X pointwise (X = the first j leaves),
and for every pair of classes it is recorded whether the profile differs. Families:
  star  F_n = AND_i (x_0 or x_i), center 1, leaves 2..n+1;
  path  P_n = AND_i (x_i or x_{i+1}) on 1..n.
Aut(F) is computed by brute force over all signed renamings up to 6 variables, and for larger n
taken as the proved group (leaf permutations for the star, reversal for the path) after checking that
the brute-force group equals it where both are available. A literal-level refinement is reported
for comparison: the multiset over literals l of (occurrences of l, occurrences of -l, l true).

Construction only; nothing archived is read. Writes experiments/results/h28-02-profile/profile.json.
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

from importlib import import_module

from experiments.claude_h28_01_selection import group, act, act_model, lit

review = import_module('experiments.results.cnf-opus-dec28-midnight-review.projection')
OUT = Path(__file__).resolve().parent.parent / 'experiments/results/h28-02-profile'
BRUTE = 6


def star(n):
    return [(1, i) for i in range(2, n + 2)], n + 1


def path(n):
    return [(i, i + 1) for i in range(1, n)], n


def proved_group(name, n, nv):
    ident = tuple(range(1, nv + 1))
    if name == 'star':
        return [(1,) + tuple(p) for p in itertools.permutations(range(2, nv + 1))]
    return [ident, tuple(range(nv, 0, -1))] if nv > 1 else [ident]


def models(cls, nv):
    out = []
    for bits in itertools.product((False, True), repeat=nv):
        true = {v for v, b in zip(range(1, nv + 1), bits) if b}
        if all(any(abs(l) in true for l in c) for c in cls):
            out.append(frozenset(true))
    return out


def as_lits(true, nv):
    return frozenset(v if v in true else -v for v in range(1, nv + 1))


def prof(cls, true):
    return tuple(sorted(review.profile(cls, true).items()))


def literal_prof(cls, true, nv):
    occ = Counter(l for c in cls for l in c)
    return tuple(sorted(Counter((occ[l], occ[-l], (abs(l) in true) == (l > 0))
                                for v in range(1, nv + 1) for l in (v, -v)).items()))


def classes(ms, H, nv):
    seen, out = {}, []
    for m in ms:
        if m in seen:
            continue
        a = as_lits(m, nv)
        orb = {frozenset(l for l in act_model(g, a) if l > 0) for g in H}
        for x in orb:
            seen[x] = len(out)
        out.append(sorted(orb, key=lambda s: sorted(s)))
    return out


def describe(name, m, nv):
    if name == 'star':
        return dict(center=1 in m, true_leaves=len(m - {1}))
    return dict(true=len(m), doubly_covered=sum(i in m and i + 1 in m for i in range(1, nv)))


def analyse(name, n):
    cls, nv = (star if name == 'star' else path)(n)
    F = frozenset(frozenset(c) for c in cls)
    if nv <= BRUTE:
        H = [g for g in group(nv) if act(g, F) == F]
        assert sorted(H) == sorted(proved_group(name, n, nv)), (name, n)
        source = 'brute force'
    else:
        H = proved_group(name, n, nv)
        assert all(act(g, F) == F for g in H)
        source = 'proved group'
    ms = models(cls, nv)
    cs = classes(ms, H, nv)
    reps = [c[0] for c in cs]
    pv = [prof(cls, r) for r in reps]
    lv = [literal_prof(cls, r, nv) for r in reps]
    for c, p, q in zip(cs, pv, lv):
        assert all(prof(cls, m) == p and literal_prof(cls, m, nv) == q for m in c)
    merged = [(i, j) for i, j in itertools.combinations(range(len(cs)), 2) if pv[i] == pv[j]]
    merged_lit = [(i, j) for i, j in itertools.combinations(range(len(cs)), 2) if lv[i] == lv[j]]
    pointwise = []
    leaves = list(range(2, nv + 1)) if name == 'star' else list(range(1, nv + 1))
    for j in range(len(leaves) + 1):
        X = set(leaves[:j]) | ({1} if name == 'star' else set())
        K = [g for g in H if all(g[x - 1] == x for x in X)]
        pointwise.append(dict(fixed=sorted(X), group=len(K), classes=len(classes(ms, K, nv)),
                              profile_values=len(set(prof(cls, m) for m in ms))))
    out = dict(family=name, n=n, variables=nv, aut=len(H), aut_source=source, models=len(ms),
               aut_classes=len(cs), sign_classes=1 if ms else 0, profile_values=len(set(pv)),
               literal_profile_values=len(set(lv)), merged_pairs=len(merged), merged_pairs_literal=len(merged_lit),
               pointwise=pointwise)
    if name == 'star':
        out['merged'] = [[describe(name, reps[i], nv), describe(name, reps[j], nv)] for i, j in merged]
        out['classes'] = [describe(name, r, nv) for r in reps]
    else:
        # The profile of a vertex cover of the path is determined by its doubly covered edges.
        by = {}
        for r, p in zip(reps, pv):
            by.setdefault(describe(name, r, nv)['doubly_covered'], set()).add(p)
        out['profile_is_function_of_doubly_covered'] = all(len(s) == 1 for s in by.values())
        out['doubly_covered_values'] = sorted(by)
    return out


def joint_invariance(trials=2000):
    """profile(gF, ga) == profile(F, a) for signed renamings g, on random small instances with a a model."""
    import random
    rnd = random.Random(28)
    G = group(4)
    bad = tested = 0
    for _ in range(trials):
        F = [tuple(rnd.choice((1, -1)) * v for v in rnd.sample(range(1, 5), rnd.randint(1, 3)))
             for _ in range(rnd.randint(1, 5))]
        a = frozenset(v if rnd.random() < .5 else -v for v in range(1, 5))
        if not all(set(c) & a for c in F):
            continue
        g = rnd.choice(G)
        gF = [tuple(lit(g, l) for l in c) for c in F]
        ga = act_model(g, a)
        tested += 1
        if prof(F, {l for l in a if l > 0}) != prof(gF, {l for l in ga if l > 0}):
            bad += 1
    return dict(trials=trials, models_tested=tested, violations=bad)


def main():
    res = dict(star=[analyse('star', n) for n in range(2, 8)],
               path=[analyse('path', n) for n in range(2, 13)],
               joint_invariance=joint_invariance())
    for k, v in res.items():
        print(k, json.dumps(v)[:400], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'profile.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    st = res['star']
    ok = (all(s['aut_classes'] == s['n'] + 2 and s['merged_pairs'] == 1 and s['merged_pairs_literal'] == 0
              and sorted(map(json.dumps, s['merged'][0]), reverse=True)
              == [json.dumps(dict(center=True, true_leaves=0)), json.dumps(dict(center=False, true_leaves=s['n']))]
              for s in st)
          and all(p['profile_is_function_of_doubly_covered'] for p in res['path'])
          and res['joint_invariance']['violations'] == 0)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
