"""F109: how many surviving split kernels does unit propagation alone refute?

For F102's 30 dense third-family UNSAT inputs and F80's 14 family-2 UNSAT
inputs: surviving covers (pruning + class collapse; F90.prepare), up to 200
per input (seed 20261224), each kernel assembled and deduplicated (F97/F98)
and normalized. Per kernel: whether unit propagation from the empty
assignment reaches a conflict (F45.propagate; a conflict proves UNSAT), the
CPU of that check, and the CPU of selector_route on the same kernel (the
split's terminal; its verdict must be UNSAT for every kernel here).

Run from the repository root: python3 -m experiments.claude_f109_unit_propagation
Written by Opus (Claude Opus 5.5) for todo.md task F109.
"""
from collections import Counter
import json
from pathlib import Path
import random
from time import process_time

import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f45_rup_proofs as F45
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f90_incremental_kernels as F90
import experiments.claude_f97_cheaper_normalize as F97
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f109-unit-propagation')
SAMPLE, SEED = 200, 20261224


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f102_dense_third_family as F102
    rng = random.Random(SEED)
    cases = []
    for mod in (F102, F80):
        truth = {r['name']: r['truth'] for r in json.loads((mod.OUT / 'run.json').read_text())['rows']}
        cases += [(mod.__name__.split('_')[-2], x) for x in mod.inputs() if not truth[x['name']]]
    agg = {}
    for fam, x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        with F42.both_sides(), F58.hoisted():
            prep = F90.prepare(cnf)
            live = prep['live'] if len(prep['live']) <= SAMPLE else rng.sample(prep['live'], SAMPLE)
            a = agg.setdefault(fam, Counter())
            for combo in live:
                k = R.physical_normalize(list(dict.fromkeys(F97.raw_assemble(prep, combo))), Counter())
                t0 = process_time()
                up = any(len(c) == 0 for c in k) or F45.propagate([tuple(c) for c in k], {}) is None
                t1 = process_time()
                verdict, _ = R.selector_route(k, Counter(), conflicts=True)
                t2 = process_time()
                a['kernels'] += 1
                a['up_refuted'] += up
                a['selector_unsat'] += verdict is False
                a['up_s'] += t1 - t0
                a['selector_s'] += t2 - t1
        a['inputs'] += 1
    summary = {f: dict(inputs=a['inputs'], kernels=a['kernels'], up_refuted=a['up_refuted'],
                       up_share=round(a['up_refuted'] / a['kernels'], 3), selector_unsat=a['selector_unsat'],
                       up_ms=round(1000 * a['up_s'] / a['kernels'], 3),
                       selector_ms=round(1000 * a['selector_s'] / a['kernels'], 3)) for f, a in agg.items()}
    (OUT / 'run.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
