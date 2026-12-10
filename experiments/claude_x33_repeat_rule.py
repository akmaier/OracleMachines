"""X33: decision rules at the 10 s budget edge, evaluated on existing paired data.

Data (no new route runs):
  pair   W34's own frozen run and W67's w34 arm: the same frozen route on the
         same 4,682 inputs in the same order (asserted by source, name and
         sha256), run at different times / loads (W67: 86 flips)
  W74    60 edge + 60 fast inputs, 3 repeats at 1, 6 and 12 concurrent jobs
Rules:
  raw        decided iff the route answered within 10 s
  margin m   decided iff answered with CPU <= 10 - m  (m = 0.5, 1, 2, 3 s)
  2-of-3     (W74 only) decided iff at least 2 of the 3 repeats answered
  2-of-3 + margin 1 s
For each rule: decisions in each run, flips between the paired runs (pair)
or between load levels (W74), coverage lost against raw, and the extra CPU
the rule would cost (repeats). The 12 s certificate budget for edge rows
cannot be evaluated without new runs above 10 s and is not attempted.

Run from the repository root: python3 -m experiments.claude_x33_repeat_rule
Written by Opus (Claude Opus 5.5) for todo.md task X33.
"""
from collections import defaultdict
import json
from pathlib import Path

OUT = Path('experiments/results/x33-repeat-rule')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a = [json.loads(l) for l in open('experiments/results/w34-freeze/run.jsonl')]
    b = [json.loads(l) for l in open('experiments/results/w67-freeze/run.jsonl')][:len(a)]
    assert all((x['source'], x['name'], x['sha256']) == (y['source'], y['name'], y['sha256']) for x, y in zip(a, b))
    res = {'pair': {}}
    for m in (None, 0.5, 1, 2, 3):
        dec = lambda r: r['w34'] and (m is None or r['w34_cpu'] <= 10 - m)
        da, db = [dec(x) for x in a], [dec(y) for y in b]
        res['pair']['raw' if m is None else f'margin_{m}'] = dict(
            run_a=sum(da), run_b=sum(db), flips=sum(x != y for x, y in zip(da, db)),
            flips_up=sum((not x) and y for x, y in zip(da, db)), flips_down=sum(x and not y for x, y in zip(da, db)),
            both=sum(x and y for x, y in zip(da, db)))
    raw_both = res['pair']['raw']['both']
    for k, v in res['pair'].items():
        v['coverage_lost_vs_raw_both'] = raw_both - v['both']
    w74 = [json.loads(l) for l in open('experiments/results/w74-load-sensitivity/run.jsonl')]
    runs = defaultdict(list)
    for r in w74:
        runs[(r['index'], r['level'])].append(r)
    group = {r['index']: r['group'] for r in w74}
    res['w74'] = {}
    for rule in ('raw_single', 'margin_1_single', '2of3', '2of3_margin_1'):
        per_level = {}
        for (i, lvl), rs in runs.items():
            if rule == 'raw_single':
                d = rs[0]['decided']
            elif rule == 'margin_1_single':
                d = rs[0]['decided'] and rs[0]['cpu'] <= 9
            elif rule == '2of3':
                d = sum(r['decided'] for r in rs) >= 2
            else:
                d = sum(r['decided'] and r['cpu'] <= 9 for r in rs) >= 2
            per_level[(i, lvl)] = d
        out = {}
        for g in ('edge', 'fast'):
            ids = sorted({i for i in group if group[i] == g})
            decided = {lvl: sum(per_level[(i, lvl)] for i in ids) for lvl in (1, 6, 12)}
            flips = sum(len({per_level[(i, l)] for l in (1, 6, 12)}) > 1 for i in ids)
            out[g] = dict(decided_by_level=decided, inputs_flipping_across_levels=flips, n=len(ids))
        out['cpu_factor'] = 3 if rule.startswith('2of3') else 1
        res['w74'][rule] = out
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
