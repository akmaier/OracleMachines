"""F63: how many distinct strong kernels does the split refute?

For F46's 11 g = 7 and F55's 12 g = 8 split refutations, rebuild every joint
cover's strong kernel (F17's strong_kernel under F42.both_sides(), with
F58.hoisted() active -- F58 showed identical hashes on all of these) and count
distinct kernel hashes; also the distinct WEAK kernels are not needed since
layer_route refutes on the strong lane here. Reported per input: joint covers,
distinct strong kernels, and kernel sizes (clauses), to see whether a
kernel-hash memo on the selector verdict could skip work.

Run from the repository root: python3 -m experiments.claude_f63_distinct_kernels
Written by Opus (Claude Opus 5.5) for todo.md task F63.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f46_seven_groups as F46
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_f55_eight_in_dispatcher as F55
import experiments.claude_f58_replay_prefix as F58
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers

OUT = Path('experiments/results/claude-f63-distinct-kernels')


def kernels(cnf):
    with F42.both_sides(), F58.hoisted():
        _, sts = C17.recover(cnf)
        covs = [[sorted(p for t in X for p in st['classes'][t]) for X in [set(c) for c in minimal_covers(st['adj'])]]
                for st in sts]
        return [C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]])
                for combo in product(*[range(len(c)) for c in covs])]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases = []
    n7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    cases += [('g7', x) for x in F50.seven_group_inputs() if x['name'] in n7]
    n8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    cases += [('g8', x) for x in F55.eight_group_inputs() if x['name'] in n8]
    rows = []
    for g, x in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        ks = kernels(cnf)
        hashes = [C17.khash(k) for k in ks]
        sizes = sorted({len(k) for k in ks})
        rows.append(dict(set=g, name=x['name'], covers=len(ks), distinct=len(set(hashes)),
                         empty_clause_kernels=sum(any(len(c) == 0 for c in k) for k in ks),
                         clauses_min=sizes[0], clauses_max=sizes[-1]))
        print(json.dumps(rows[-1]), flush=True)
    summary = {g: dict(inputs=sum(r['set'] == g for r in rows),
                       covers=sum(r['covers'] for r in rows if r['set'] == g),
                       distinct=sum(r['distinct'] for r in rows if r['set'] == g),
                       empty_clause_kernels=sum(r['empty_clause_kernels'] for r in rows if r['set'] == g))
               for g in ('g7', 'g8')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
