"""F19: check the generator-level pairwise-clash argument for every r = 2..8.

For essential_family(seed, r) with and without paired defects, SAT and UNSAT
seeds (cube and prism side 3), canonical and 612383: capture every repaired
group and run F15's clash certificate. Also record, per group, the twin-support
sizes of the + and - types and the pairs whose twin supports are disjoint
(the proof predicts: exactly the r half/mate pairs, each clashing only on its
indispensable bit y_i).

Run from the repository root: python3 -m experiments.claude_f19_clash_all_r
Written by Opus (Claude Opus 5.5) for todo.md task F19.
"""
from collections import Counter
import json

import experiments.cnf_two_center_router as R
from experiments.claude_f7_two_groups import capture_all, group_structure
from experiments.claude_f15_pairwise_clash import clash_certificate
from experiments.measure_cnf_completed_templates import HELD_OUT, essential_family
from experiments.measure_cnf_occurrence_elimination import prism_seed
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation


def main():
    stats, rows = Counter(), []
    seeds = [('empty_sat', []), ('cube_unsat', CUBE), ('prism3_sat', prism_seed(3, True)),
             ('prism3_unsat', prism_seed(3, False))]
    for r in range(2, 9):
        for sname, seed in seeds:
            for paired in (False, True):
                raw, _ = essential_family(seed, r, paired_defects=paired)
                for shuffle in (None, HELD_OUT):
                    cnf = R.physical_normalize(presentation(raw, shuffle)[0], Counter())
                    groups, _ = capture_all(cnf)
                    for classes, anchor, size in groups:
                        st = group_structure(classes, anchor)
                        ok, pairs = clash_certificate(classes, anchor)
                        twin_mask = anchor[0] | anchor[1]
                        plus = [t for t, o in st['orient'].items() if o == '+']
                        minus = [t for t, o in st['orient'].items() if o == '-']
                        disjoint = sum(1 for (pp, pn) in plus for (mp, mn) in minus
                                       if not ((pp | pn) & (mp | mn) & twin_mask))
                        rows.append(dict(r=r, seed=sname, paired=paired, shuffle=shuffle, clash=ok, pairs=pairs,
                                         disjoint_twin_pairs=disjoint, plus=len(plus), minus=len(minus)))
                        stats['groups'] += 1
                        stats['clash'] += bool(ok)
                        stats['disjoint_equals_r'] += disjoint == r
                    stats['inputs'] += 1
                    stats['no_group'] += not groups
    print(json.dumps(dict(stats=dict(stats), rows=rows), indent=1))


if __name__ == '__main__':
    main()
