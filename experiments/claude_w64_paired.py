"""W64 paired: W13's original binding against W64's late capacity binding, in one process.

W61's run compared W64's fixed arms with W37b's RECORDED W26 arm, which ran
under different machine load (W58: budget-edge rows flip with load). Here
both bindings run interleaved per input, twice each (old, fixed, old,
fixed), on the presentations where W26's guard refines: W27's 195
shuffles, the first 3 of W12's 10 shuffles per instance (225), and W36's 24. Arms: W26.guarded
(W13's patch: V74's original capacity) and W64.guarded (late binding:
V81's fast capacity inside V81.route). 10 CPU s, trial().

Run from the repository root: python3 -m experiments.claude_w64_paired
Written by Opus (Claude Opus 5.5) for todo.md task W64.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w26_refine_guard as W26
import experiments.claude_w37_tighter_guard as W37
import experiments.claude_w64_capacity_binding as W64

OUT = Path('experiments/results/w64-paired')
ARMS = (('old', W26.guarded), ('fixed', W64.guarded), ('old2', W26.guarded), ('fixed2', W64.guarded))


def selected():
    seen = Counter()
    for s, n, p, raw in W37.inputs():
        if s == 'w36' or (s == 'w27' and p != 'original'):
            yield s, n, p, raw
        elif s == 'w12' and p != 'original':
            seen[n] += 1
            if seen[n] <= 3:                       # the first 3 of each instance's 10 shuffles
                yield s, n, p, raw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for s, n, p, raw in selected():
            cnf = [tuple(c) for c in raw]
            row = dict(set=s, name=n, presentation=p)
            for tag, r in ARMS:
                try:
                    t = V89.safe_trial(cnf, False, r)
                except V93.Slice:
                    t = dict(answer=None, cpu_seconds=10.0, work=Counter())
                row[tag], row[f'{tag}_cpu'], row[f'{tag}_wrong'] = t['answer'] is not None, round(t['cpu_seconds'], 3), t['answer'] is True
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for st in ('w36', 'w12', 'w27'):
        g = [r for r in rows if r['set'] == st]
        s[st] = dict(n=len(g), **{a: sum(r[a] for r in g) for a, _ in ARMS},
                     cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a, _ in ARMS},
                     fixed_both_old_neither=sum(r['fixed'] and r['fixed2'] and not r['old'] and not r['old2'] for r in g),
                     old_both_fixed_neither=sum(r['old'] and r['old2'] and not r['fixed'] and not r['fixed2'] for r in g),
                     flips_within_arm=sum((r['old'] != r['old2']) + (r['fixed'] != r['fixed2']) for r in g))
    s['wrong'] = sum(r[f'{a}_wrong'] for r in rows for a, _ in ARMS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
