"""F104: duplicate kernels among the split's surviving covers.

For F96's three and F102's four over-cap inputs: every surviving cover
(after pruning and class collapse; F90.prepare) is assembled (F97's raw
clause list) and deduplicated; its clause SET is hashed before any
normalization. Reported: surviving covers, distinct raw clause sets, and a
consistency check -- within each class of equal raw sets, every member's
physical_normalize output must be identical (normalization is applied to
all members here, so the check is exhaustive).

Run from the repository root: python3 -m experiments.claude_f104_duplicate_kernels
Written by Opus (Claude Opus 5.5) for todo.md task F104.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f90_incremental_kernels as F90
import experiments.claude_f97_cheaper_normalize as F97
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f104-duplicate-kernels')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f102_dense_third_family as F102
    over102 = {r['name'] for r in json.loads((F102.OUT / 'run.json').read_text())['rows'] if r['status'] != 'decided'}
    cases = [x for x in F80.inputs() if x['name'] in ('f2_g7_29', 'f2_g8_19', 'f2_g8_20')]
    cases += [x for x in F102.inputs() if x['name'] in over102]
    rows = []
    for x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides(), F58.hoisted():
            prep = F90.prepare(cnf)
            classes = {}
            t_hash = t_norm = 0.0
            for combo in prep['live']:
                t0 = process_time()
                key = frozenset(F97.raw_assemble(prep, combo))
                t1 = process_time()
                n = R.physical_normalize(list(dict.fromkeys(F97.raw_assemble(prep, combo))), Counter())
                t2 = process_time()
                classes.setdefault(key, set()).add(n)
                t_hash += t1 - t0
                t_norm += t2 - t1
        consistent = sum(len(v) == 1 for v in classes.values())
        rows.append(dict(name=x['name'], survivors=len(prep['live']), distinct_raw_sets=len(classes),
                         classes_consistent=consistent, classes=len(classes),
                         distinct_share=round(len(classes) / len(prep['live']), 3),
                         hash_ms=round(1000 * t_hash / len(prep['live']), 3),
                         normalize_ms=round(1000 * t_norm / len(prep['live']), 3)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
