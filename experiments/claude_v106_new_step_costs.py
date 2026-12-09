"""V106: cost of the new certificate steps before they enter a freeze (the V48 lesson).

Each step runs alone (10 CPU s cap via trial()) on V38's 2,178 controls and
on V67's 3,023 frozen inputs:
  ordering   V95's direct ordering-principle proofs
  eo_xor     V96 with V98's RUP pre-pass (exclusions derived by unit propagation)
  ek_xor     V99's exactly-k parity groups
  eo_modq    V101's mod-3 exactly-one combination
Reported: decisions (and decisions on SAT inputs -- must be 0), CPU per step,
inputs above 0.5 s and 1 s, maximum, total.

Run from the repository root: python3 -m experiments.claude_v106_new_step_costs
Written by Opus (Claude Opus 5.5) for todo.md task V106.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v95_ordering_proofs as V95
import experiments.claude_v98_parity_heldout as V98
import experiments.claude_v99_even_colouring as V99
import experiments.claude_v101_count3 as V101

OUT = Path('experiments/results/claude-v106-new-step-costs')
STEPS = (('ordering', V95.route), ('eo_xor', V98.prepass_route), ('ek_xor', V99.route), ('eo_modq', V101.route))


def main():
    import experiments.claude_v38_cdcl_vs_union as V38
    import experiments.claude_v67_ordered_certified as V67
    OUT.mkdir(parents=True, exist_ok=True)
    items = [('v38', p, n, raw, t) for g, p, n, raw, t, *_ in V38.items()]
    items += [('v67', f'{g}:{p}', n, raw, t) for g, p, n, raw, t in V67.items()]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, panel, name, raw, truth in items:
            row = dict(source=src, panel=panel, name=name, truth=truth)
            for tag, r in STEPS:
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in ('v38', 'v67'):
        g = [r for r in rows if r['source'] == src]
        for tag, _ in STEPS:
            c = sorted(r[f'{tag}_cpu'] for r in g)
            s[f'{src}|{tag}'] = dict(n=len(g), decided=sum(r[tag] for r in g), decided_sat=sum(r[tag] and r['truth'] for r in g),
                                     over_0_5s=sum(x > 0.5 for x in c), over_1s=sum(x > 1 for x in c),
                                     max=c[-1], total=round(sum(c), 1),
                                     slow_panels=dict(Counter(r['panel'] for r in g if r[f'{tag}_cpu'] > 0.5).most_common(5)),
                                     decided_panels=dict(Counter(r['panel'] for r in g if r[tag]).most_common(8)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
