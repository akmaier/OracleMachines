"""Y1: separate base-family gains from presentation gains (X102 panel, v7 vs v6; X13 holdout as the untouched check).

Counting only (no new runs). Inputs:
  - X102's regenerated panel: experiments/results/x102-untouched-mixes-policy/run.jsonl (80 rows: 20 base ids, each the
    base bytes + 3 transforms, sha256 per row); the v7 / v6 outcomes on exactly these bytes come from X105's paired run
    (experiments/results/x105-policy-v7/run.jsonl, panel 'x102', matched by id; the byte hash is checked against X102's)
  - X13's locked holdout (experiments/results/x13-locked-holdout/run.jsonl; 24 bases x 4 presentations, v7 vs v6)
Levels: exact bytes (each presentation), and per base: first presentation (the base bytes), any presentation, all
presentations, count of presentations. Uncertainty: transforms of one base are not independent, so base-level
comparisons use the base as the unit (sign test over bases with a difference; Clopper-Pearson 95 % interval for the
share of bases with a v7 advantage). X102 is the panel used to set v7's gate (X105), so its numbers are in-sample;
X13 is the out-of-sample check. Negative control: X13's 48 SAT presentations (both arms must answer SAT or not at all).

Run from the repository root: python3 -m experiments.claude_y1_base_vs_presentation
Written by Opus (Claude Opus 5.5) for todo.md task Y1.
"""
from collections import defaultdict
import json
from math import comb
from pathlib import Path

OUT = Path('experiments/results/y1-base-vs-presentation')


def sign_p(plus, minus):
    n = plus + minus
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0


def clopper_pearson(x, n, a=0.05):
    if n == 0:
        return (0.0, 1.0)

    def beta_q(p, lo):                                    # bisection on the binomial tail
        a_, b_ = 0.0, 1.0
        for _ in range(60):
            m = (a_ + b_) / 2
            tail = sum(comb(n, i) * m ** i * (1 - m) ** (n - i) for i in (range(x, n + 1) if lo else range(0, x + 1)))
            if (tail < p) == lo:
                a_ = m
            else:
                b_ = m
        return (a_ + b_) / 2
    return (0.0 if x == 0 else beta_q(a / 2, True), 1.0 if x == n else beta_q(a / 2, False))


def levels(rows, base_of, first_of, a, b):
    ok = lambda r, arm: r[arm]['result'] == 'certified'
    byte = dict(n=len(rows), **{arm: sum(ok(r, arm) for r in rows) for arm in (a, b)},
                gains=sorted(r['id'] for r in rows if ok(r, a) and not ok(r, b)), losses=sorted(r['id'] for r in rows if ok(r, b) and not ok(r, a)))
    byte['sign_p'] = sign_p(len(byte['gains']), len(byte['losses']))
    per = defaultdict(list)
    for r in rows:
        per[base_of(r)].append(r)
    base = {}
    for lvl in ('first', 'any', 'all', 'count'):
        val = {}
        for bid, g in per.items():
            if lvl == 'first':
                val[bid] = {arm: int(ok(next(r for r in g if first_of(r)), arm)) for arm in (a, b)}
            elif lvl == 'any':
                val[bid] = {arm: int(any(ok(r, arm) for r in g)) for arm in (a, b)}
            elif lvl == 'all':
                val[bid] = {arm: int(all(ok(r, arm) for r in g)) for arm in (a, b)}
            else:
                val[bid] = {arm: sum(ok(r, arm) for r in g) for arm in (a, b)}
        plus = sorted(k for k, v in val.items() if v[a] > v[b])
        minus = sorted(k for k, v in val.items() if v[b] > v[a])
        base[lvl] = dict(bases=len(val), **{arm: sum(v[arm] for v in val.values()) for arm in (a, b)}, gains=plus, losses=minus,
                         sign_p=sign_p(len(plus), len(minus)),
                         share_v7_ahead=len(plus) / len(val), share_ci95=clopper_pearson(len(plus), len(val)))
    return dict(bytes=byte, base=base)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    x102 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x102-untouched-mixes-policy/run.jsonl')}
    x105 = [json.loads(l) for l in open('experiments/results/x105-policy-v7/run.jsonl') if json.loads(l)['panel'] == 'x102']
    assert len(x105) == 80 and set(r['id'] for r in x105) == set(x102)
    rows = [dict(id=r['id'], sha256=x102[r['id']]['sha256'], base=x102[r['id']]['base'],
                 seed=x102[r['id']]['seed'], v7=r['x105'], v6=r['x99']) for r in x105]
    s102 = levels(rows, lambda r: r['base'], lambda r: r['seed'] is None, 'v7', 'v6')
    x13 = [json.loads(l) for l in open('experiments/results/x13-locked-holdout/run.jsonl')]
    s13 = levels([r for r in x13 if r['truth'] is False], lambda r: r['base'], lambda r: r['presentation'] == 'base', 'v7', 'v6')
    sat = [r for r in x13 if r['truth'] is True]
    neg = dict(n=len(sat), **{a: dict(certified=sum(r[a]['result'] == 'certified' for r in sat),
                                      wrong=sum(r[a]['result'] == 'certified' and r[a].get('answer') is False for r in sat)) for a in ('v7', 'v6')})
    s = dict(x102_in_sample=s102, x13_unsat_out_of_sample=s13, x13_sat_negative_control=neg,
             gate_set_on='X102 (X105 used X102 ordering costs for its 1,200-clause cap and X102 / X96 for the design)')
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
