"""P30-12: isolated units plus one compatible binary clause on the four-threshold Gray square (local exposure).

Checks for the argument in the doc:
  * table classes used by the modified upper tree, by exact signed-bijection classes (K28-01 canon):
    every compatible binary clause leaf has the same arity-2 class B2, which differs from the fully forced arity-2
    class F2; a core unit joined with a hidden fresh unit has the unit-leaf class F1; a core unit, a hidden-then-
    exposed fresh unit and a second core unit fully exposed give the fully forced arity-3 class F3; the prefix chain
    step (2), (h), (3), (4) with h hidden gives F3 on {2, 3, 4}; the end gadgets (fresh-only clause and boundary
    clause) reach F1 and F3 before the clause and the empty class after it;
  * the unresolved windows of unit counts: with q fresh units (including the clause's) and c fresh literal
    occurrences in the clause (c = 2 for a fresh-only clause, 1 for a clause on x), mark i is 2 when q + c <= q_(i-1)
    (morning path bound) and 1 when q >= q_i + c + 1 (q_i markers, one prefix helper, the clause's own units).
    A Gray separation of the edge {rank 1, rank 4} from the square needs a non-monotone pattern 2,1,2,2 or 1,1,2,1,
    possible only for q_j - c < q <= q_j + c with j = 1 or 3. Computed at L = 1, D = 2, r = 2, n = 2^180 and 2^240.

Writes experiments/results/p30-12-binary/binary.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab, canon
from experiments.claude_p30_09_paths import scaling

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-12-binary'


def cls(clauses, xs):
    xs = sorted(xs)
    return (len(xs), canon(tab(clauses, xs), xs)) if xs else (0, tuple(tab(clauses, xs)))


def class_checks():
    out = {}
    binaries = [(a * 5, b * 6) for a, b in itertools.product((1, -1), repeat=2) if a > 0 or b > 0]
    binaries += [(a * 1, b * 5) for a, b in itertools.product((1, -1), repeat=2) if a > 0 or b > 0]
    b2 = {cls([c], {abs(l) for l in c}) for c in binaries}
    F1 = cls([(2,)], {2})
    F2 = cls([(2,), (3,)], {2, 3})
    F3 = cls([(2,), (3,), (4,)], {2, 3, 4})
    out['binary_leaves_one_class'] = len(b2) == 1
    out['B2_differs_from_F2'] = b2 != {F2}
    out['block_start_is_F1'] = cls([(2,), (20,)], {2}) == F1
    out['block_second_is_F3'] = cls([(2,), (20,), (3,)], {2, 3, 20}) == F3
    out['prefix_helper_steps'] = (cls([(2,), (21,)], {2}) == F1 and cls([(2,), (21,), (3,)], {2, 3, 21}) == F3
                                  and cls([(2,), (21,), (3,), (4,)], {2, 3, 4}) == F3)
    # end gadget, fresh-only clause on 5, 6: root part R (here the unit on x) gains (5), then (6) exposing 5, 6, 1
    out['fresh_gadget'] = (cls([(1,), (5,)], {5}) == F1 and cls([(1,), (5,), (6,)], {1, 5, 6}) == F3
                           and all(cls([(1,), (5,), (6,), c], set()) == cls([(1,)], set()) for c in binaries[:3]))
    # end gadget, clause on x and 5: R + (5) exposing 1, 5 and a forced core position 2
    out['boundary_gadget'] = (cls([(1,), (2,), (5,)], {1, 2, 5}) == F3
                              and all(cls([(1,), (2,), (5,), c], set()) == cls([(1,)], set()) for c in binaries[3:]))
    return out


def windows(n):
    S = scaling(1, 2, 2, n)
    q = S['q']
    res = {}
    for name, c in (('fresh_only', 2), ('on_boundary', 1)):
        res[name] = {f'near_q{j}': [q[j] - c + 1, q[j] + c] for j in (1, 3)}
    return dict(n_bits=n.bit_length(), q=q, checks_ok=all(S['checks'].values()), unresolved=res)


def pattern_check():
    """Abstract check: with marks below the unknown ones at 1 and above at 2, list (unknown marks) -> separations."""
    seps = {}
    for j in range(1, 4):
        for a, b in itertools.product((1, 2), repeat=2):
            pat = [1] * (j - 1) + [a, b] + [2] * (4 - j - 1)
            if pat[0] == pat[3] and (pat[1] != pat[0] or pat[2] != pat[0]):
                seps.setdefault(j, []).append(pat)
    single = []
    for j in range(1, 5):
        for a in (1, 2):
            pat = [1] * (j - 1) + [a] + [2] * (4 - j)
            if pat[0] == pat[3] and (pat[1] != pat[0] or pat[2] != pat[0]):
                single.append(pat)
    return dict(two_unknown=seps, one_unknown=single)


def main():
    cc = class_checks()
    ok = all(cc.values())
    pc = pattern_check()
    ok &= pc['one_unknown'] == [] and sorted(pc['two_unknown']) == [1, 3]
    ws = [windows(2 ** 180), windows(2 ** 240)]
    ok &= all(w['checks_ok'] for w in ws)
    data = dict(classes=cc, patterns={'two_unknown': {str(k): v for k, v in pc['two_unknown'].items()},
                                      'one_unknown': pc['one_unknown']}, windows=ws)
    print(json.dumps(dict(classes=cc, patterns=data['patterns'],
                          windows=[w['unresolved'] for w in ws])), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'binary.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
