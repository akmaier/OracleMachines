"""T19-11: AR9's 10 capped Golomb m = 11, L = 71 cases split further on positions 11-16 (64 sub-cases each, 640 in all);
V89 per sub-case (source + the case's 10 units + 6 more), 600 s cap per sub-case, 5 h CPU budget; sub-cases in seeded
order (random.Random('t19-11')) so an interrupted run samples every hard case. Reported per original case: refuted /
capped / unreached sub-cases and CPU; whether any original case is fully refuted.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_11_golomb_subsplit
Written by Opus (Claude Opus 5.5) for todo.md task T19-11.
"""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import random
import time

OUT = Path('experiments/results/t19-11-golomb-subsplit')
CAP, BUDGET = 600.0, 5 * 3600.0


def main():
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/ar9-golomb11-split/cases.jsonl')]
    hard = [r['sigma'] for r in rows if r['result'] == 'capped']
    sep2 = [p + 1 for p in range(11, 17)]
    subs = [(tuple(h), [v if b else -v for v, b in zip(sep2, bits)]) for h in hard for bits in product((0, 1), repeat=6)]
    random.Random('t19-11').shuffle(subs)
    g = [list(c) for c in AL4.golomb(11, 71)]
    t_all = time.process_time()
    log = (OUT / 'subcases.jsonl').open('w')
    out = []
    for h, s2 in subs:
        left = BUDGET - (time.process_time() - t_all)
        if left <= 1:
            break
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(g + [[l] for l in list(h) + s2], Counter()), min(CAP, left))
        except V93.Slice:
            r = None
        row = dict(case=list(h), sub=s2, result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2))
        out.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
    per = defaultdict(Counter)
    for r in out:
        per[str(r['case'])][r['result']] += 1
    s = dict(hard_cases=len(hard), subcases=len(subs), run=len(out), total_cpu=round(sum(r['cpu'] for r in out), 1),
             per_case={k: dict(v, unreached=64 - sum(v.values())) for k, v in per.items()},
             fully_refuted=[k for k, v in per.items() if v.get('UNSAT', 0) == 64])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
