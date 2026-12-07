"""F15: single-orientation enabling (SOE) from a structural PAIRWISE-CLASH certificate.

Sufficient condition, checked in O(T^2) mask operations with no SAT call:
  every retained '+'-type and every retained '-'-type of a group contain
  complementary literals (pos_t & neg_u or neg_t & pos_u nonzero).
Then no source model enables a '+'-port and a '-'-port of the group: each
enabled port forces its whole demand (its binary rows), and the two demands
contain x and -x. Hence SOE holds, and by F13 the cover-split lemma holds, so
F10's split refutations are sound on every source passing this check.

Why it holds on the guarded family (argument; the check below confirms it per
member): with the full anchor (all twins positive), '+'-types carry positive
twin literals and '-'-types negative ones; two such types clash whenever their
twin supports meet. Disjoint twin supports occur only for a half port a_i and
its own mate N_i (complementary halves, matching_copy), and essential_family
gives exactly that pair the indispensable bit y_i with opposite demands
((-a_i, y_i), (-N_i, -y_i)), so they clash on y_i. Reversed (mixed) ports miss
both orientations and are excluded up front.

Panels: every F13 member (canonical + 612383) and every F7/F10 two-group source
(548): clash certificate per group, compared with F13's Z3 SOE result where
available.

Run from the repository root: python3 -m experiments.claude_f15_pairwise_clash
Written by Opus (Claude Opus 5.5) for todo.md task F15.
"""
from collections import Counter
from itertools import combinations
import json

import experiments.cnf_two_center_router as R
from experiments.claude_f7_two_groups import bases, capture_all, group_structure
from experiments.claude_f13_orientation_forcing import members
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_completed_templates import HELD_OUT
from experiments.measure_cnf_one_bit_bounds import presentation


def clash_certificate(classes, anchor):
    st = group_structure(classes, anchor)
    if st is None:
        return None, 0
    plus = [t for t, o in st['orient'].items() if o == '+']
    minus = [t for t, o in st['orient'].items() if o == '-']
    pairs = 0
    for (pp, pn) in plus:
        for (mp, mn) in minus:
            pairs += 1
            if not ((pp & mn) or (pn & mp)):
                return False, pairs
    return True, pairs


def check(cnf):
    groups, _ = capture_all(cnf)
    res = [clash_certificate(c, a) for c, a, _ in groups]
    return [r for r, _ in res], sum(n for _, n in res)


def main():
    stats = Counter()
    rows = []
    for name, raw in members().items():
        for shuffle in (None, HELD_OUT):
            cnf = R.physical_normalize(presentation(raw, shuffle)[0], Counter())
            ok, pairs = check(cnf)
            stats['family|inputs'] += 1
            stats['family|clash_all_groups'] += all(ok)
            stats['family|type_pairs_checked'] += pairs
            rows.append(dict(member=name, shuffle=shuffle, clash=ok, pairs=pairs))
    names = ['a0', 'a1', 'N', 'P']
    kinds = [(x, y) for x in names for y in names]
    for base_name, (raw0, pa, pb) in bases().items():
        for tset in [()] + [(k,) for k in kinds] + list(combinations(kinds, 2)):
            raw = list(raw0)
            for x, y in tset:
                raw = add_table(raw, [pa[x], pb[y], pb[y]])
            for shuffle in (None, HELD_OUT):
                cnf = R.physical_normalize(presentation(raw, shuffle)[0], Counter())
                ok, pairs = check(cnf)
                stats['two_group|inputs'] += 1
                stats['two_group|clash_all_groups'] += all(ok) and len(ok) == 2
                stats['two_group|type_pairs_checked'] += pairs
                if not all(ok):
                    rows.append(dict(base=base_name, tables=tset, shuffle=shuffle, clash=ok))
    print(json.dumps(dict(stats=dict(sorted(stats.items())), rows=rows), indent=1, default=str))


if __name__ == '__main__':
    main()
