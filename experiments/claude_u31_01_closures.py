"""U31-01: can the two closures characterize all compatible binary tests? (December 31 noon review, Section 1.)

On actual transfer relations, Section 1 is checked independently by brute force over families. The relation t -> S
is the matching criterion (the T31-03 `Structure.transfers`, which is the morning theorem audited in T31-01). The
domain is every (core, sign) of the T31-03 structures whose type universe has at most 7 types.
  C(S) = {t : t -> S},   D(S) = S u {t : some s in S has s -> {t}}.
  * closure laws for every family: C and D extensive, monotone and idempotent (idempotence of C is composition of
    layout replacements, including placements); C(empty) = D(empty) = empty; t -> S monotone in S;
  * valid binary scores: f: types -> {1, 2} with t -> S implying f(t) >= min f(S) for every nonempty S, tested
    against every (t, S) directly; checks that f is valid exactly when E = f^-1(2) satisfies C(E) = E;
  * the lemma: for every pair of families, equal attained score sets under every valid f iff equal (C, D);
  * the two separating scores in the stated direction: for t in C(A) \\ C(B), f = 2 on C(B) gives only 2 on B and
    some 1 on A; for t in D(A) \\ D(B), f = 2 on C({t}) gives some 2 on A and none on B; both scores valid;
  * the largest equivalent family C(S) n D(S): equivalent to S, and containing every family equivalent to S;
  * the two-value step: with scores in {1, 2, 3} under the same implication, count pairs of families with equal
    closures but different attained sets.

Writes experiments/results/u31-01-closures/closures.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_t31_03_collective import Structure, structures

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-01-closures'
MAXT = 7


def audit(st):
    n = len(st.types)
    full = 1 << n
    members = [[t for t in range(n) if m >> t & 1] for m in range(full)]
    tr = [[False] * full for _ in range(n)]
    for t in range(n):
        for m in range(1, full):
            tr[t][m] = st.transfers(t, set(members[m]))
    C = [sum(1 << t for t in range(n) if tr[t][m]) for m in range(full)]
    D = [m | sum(1 << t for t in range(n) if any(st.single[s][t] for s in members[m])) for m in range(full)]
    r = {}
    r['monotone_relation'] = all(not tr[t][a] or tr[t][a | b] for t in range(n) for a in range(full) for b in range(full)
                                 if a & b == 0 and a) if n <= 5 else all(
        not tr[t][m] or tr[t][m | (1 << u)] for t in range(n) for m in range(1, full) for u in range(n))
    r['C_laws'] = all((m & C[m]) == m and C[C[m]] == C[m] for m in range(full)) and all(
        (C[m] & C[m | (1 << u)]) == C[m] for m in range(full) for u in range(n)) and C[0] == 0
    r['D_laws'] = all((m & D[m]) == m and D[D[m]] == D[m] for m in range(full)) and all(
        (D[m] & D[m | (1 << u)]) == D[m] for m in range(full) for u in range(n)) and D[0] == 0

    def valid(f):
        return all(not tr[t][m] or f[t] >= min(f[s] for s in members[m]) for t in range(n) for m in range(1, full))

    fs, closed_ok, validE = [], True, []
    for E in range(full):
        f = [2 if E >> t & 1 else 1 for t in range(n)]
        v = valid(f)
        validE.append(v)
        closed_ok &= v == (C[E] == E)
        if v:
            fs.append(f)
    r['valid_iff_closed'] = closed_ok
    r['valid_scores'] = len(fs)

    def resp(m, scores):
        return tuple(frozenset(f[t] for t in members[m]) for f in scores)

    R = [resp(m, fs) for m in range(full)]
    lemma = all((R[a] == R[b]) == (C[a] == C[b] and D[a] == D[b]) for a in range(full) for b in range(a + 1, full))
    r['lemma'] = lemma
    # the two separating scores
    sep_ok = True
    for a in range(1, full):
        for b in range(1, full):
            for t in range(n):
                if C[a] >> t & 1 and not C[b] >> t & 1:
                    # f = 2 exactly on C(B): only twos on B, some one on A
                    sep_ok &= validE[C[b]] and (b & ~C[b]) == 0 and (a & ~C[b]) != 0
                if D[a] >> t & 1 and not D[b] >> t & 1:
                    # f = 2 exactly on C({t}): some two on A, none on B
                    E = C[1 << t]
                    sep_ok &= validE[E] and (a & E) != 0 and (b & E) == 0
    r['separating_scores'] = sep_ok
    largest = True
    for m in range(1, full):
        L = C[m] & D[m]
        largest &= R[L] == R[m] and all((b & ~L) == 0 for b in range(full) if R[b] == R[m])
    r['largest_equivalent'] = largest
    # ternary scores under the same implication
    f3 = [f for f in itertools.product((1, 2, 3), repeat=n)
          if all(not tr[t][m] or f[t] >= min(f[s] for s in members[m]) for t in range(n) for m in range(1, full))]
    R3 = [resp(m, f3) for m in range(full)]
    r['ternary_pairs_equal_closures_different_sets'] = sum(
        1 for a in range(1, full) for b in range(a + 1, full) if C[a] == C[b] and D[a] == D[b] and R3[a] != R3[b])
    r['pairs_equal_closures'] = sum(1 for a in range(1, full) for b in range(a + 1, full)
                                    if C[a] == C[b] and D[a] == D[b])
    r['types'] = n
    return r


def main():
    checks = ('monotone_relation', 'C_laws', 'D_laws', 'valid_iff_closed', 'lemma', 'separating_scores',
              'largest_equivalent')
    data, ok = {}, True
    for label, mixed in (('positive_private_structures', False), ('mixed_sign_two_nonunit_structures', True)):
        tot = dict(cases=0, skipped_over_7_types=0, failures={k: 0 for k in checks}, by_types={}, pairs_equal_closures=0,
                   ternary_pairs_equal_closures_different_sets=0, ternary_example=None)
        for core in structures(mixed):
            for beta in (1, -1):
                st = Structure(core, beta)
                if len(st.types) > MAXT:
                    tot['skipped_over_7_types'] += 1
                    continue
                r = audit(st)
                tot['cases'] += 1
                tot['by_types'][str(r['types'])] = tot['by_types'].get(str(r['types']), 0) + 1
                for k in checks:
                    tot['failures'][k] += not r[k]
                tot['pairs_equal_closures'] += r['pairs_equal_closures']
                tot['ternary_pairs_equal_closures_different_sets'] += r['ternary_pairs_equal_closures_different_sets']
                if r['ternary_pairs_equal_closures_different_sets'] and tot['ternary_example'] is None:
                    tot['ternary_example'] = dict(core=core, beta=beta, types=[list(t) for t in st.types])
        data[label] = tot
        ok &= not any(tot['failures'].values())
        print(label, tot, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'closures.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
