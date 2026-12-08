"""F71: why g9_39 has no prunable covers, and how much kernels share.

On F62's 10 g = 9 refutations: per input, the active tables per kind (intra-
group, cross), the number of (group, cover) choices that exclude ports, the
distinct and empty-clause strong kernels among the 512 joint covers (F63's
kernels(), under F42's rule with F58's hoisted replay), kernel sizes, and --
for every pair of joint covers that differ in exactly one group -- the
fraction of clauses the two strong kernels share (|K1 & K2| / |K1 | K2|),
which bounds what incremental kernel construction could reuse.

Run from the repository root: python3 -m experiments.claude_f71_kernel_sharing
Written by Opus (Claude Opus 5.5) for todo.md task F71.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import statistics

import experiments.claude_f63_distinct_kernels as F63
import experiments.claude_f69_state_enumeration as F69
import experiments.claude_f70_state_search as F70
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f71-kernel-sharing')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for x in F69.nine_group_unsat():
        cnf = R.physical_normalize(x['raw'], Counter())
        states, sts, port_type, cross = F70.structures(x['raw'])
        ks = F63.kernels(cnf)
        g = len(sts)
        combos = list(product(*[range(2)] * g))
        assert len(combos) == len(ks)
        index = {c: i for i, c in enumerate(combos)}
        sets = [frozenset(map(tuple, k)) for k in ks]
        share = []
        for c in combos:
            for gi in range(g):
                if c[gi] == 0:
                    d = c[:gi] + (1,) + c[gi + 1:]
                    a, b = sets[index[c]], sets[index[d]]
                    share.append(len(a & b) / len(a | b) if a | b else 1.0)
        sizes = [len(k) for k in ks]
        rows.append(dict(name=x['name'], groups=g, cross_tables=len(cross),
                         distinct=len(set(sets)), empty_clause=sum(() in s for s in sets),
                         size_min=min(sizes), size_median=statistics.median(sizes), size_max=max(sizes),
                         share_mean=round(statistics.mean(share), 3), share_min=round(min(share), 3)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
