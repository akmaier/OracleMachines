"""X136: which hole-size measure should gate the canonical order (measured alternative, after X130).

v7d..v7j order a source's holes only if every hole has <= 2,200 local clauses (X113's cap, set from X108's timings).
X130 showed renamed G1 k = 3, n = 48 (an adder class of 3,262 local clauses) can never be ordered, while e.g. renamed
G3 n = 48 (max 1,711) is admitted but its ordering alone takes 8.6 s. Here, without any new policy run:
  fit       X103 first-largest ordering CPU (X130's renamed profile, 12 inputs) against (a) the largest hole's local
            clauses and (b) the total local clauses over all holes; log-log correlation and fitted exponent
  outcomes  on every renamed mixed input of X124 (fresh, v7g) and X127 (holdout, v7j), holes_of's two measures and the
            policy's outcome; reported: the certified / uncertified split by each measure, and the largest certified
            and smallest uncertified value of each
The cap proposed from this is reported, not adopted: adopting it would be a new policy version with its own frozen
manifest and paired run.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x136_order_cap X124WORK X127PANEL
Written by Opus (Claude Opus 5.5) for todo.md task X136.
"""
import json
import math
from pathlib import Path
import sys

OUT = Path('experiments/results/x136-order-cap')


def fit(xs, ys):
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    sxy = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    sxx, syy = sum((a - mx) ** 2 for a in lx), sum((b - my) ** 2 for b in ly)
    return dict(corr=round(sxy / math.sqrt(sxx * syy), 3), exponent=round(sxy / sxx, 2), intercept=round(my - sxy / sxx * mx, 3))


def sizes(path):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x60_shape_classes as X60
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    _, holes = X60.holes_of(cnf)
    loc = [len(h['local']) for h in holes]
    return max(loc), sum(loc)


def main(x124work, x127panel):
    OUT.mkdir(parents=True, exist_ok=True)
    prof = [json.loads(l) for l in open('experiments/results/x130-mixed-k3-frontier/run.jsonl') if json.loads(l)['presentation'] == 't0']
    pts = [(max(c['local'] for c in r['classes']), sum(c['local'] * c['members'] for c in r['classes']), r['stages']['order']) for r in prof]
    s = dict(fit_max_local=fit([p[0] for p in pts], [p[2] for p in pts]), fit_total_local=fit([p[1] for p in pts], [p[2] for p in pts]))
    rows = []
    for l in open('experiments/results/x124-policy-v7g/run.jsonl'):
        r = json.loads(l)
        if r['set'] == 'fresh':
            mx, tot = sizes(Path(x124work) / 'src' / f"{r['id']}.cnf")
            rows.append(dict(id=r['id'], source='x124', policy='v7g', k=r['k'], n=r['n'], max_local=mx, total_local=tot, certified=r['v7g']['result'] == 'certified'))
    for l in open('experiments/results/x127-third-holdout/run.jsonl'):
        r = json.loads(l)
        if r['family'] != 'R' and r['presentation'] != 'base' and r['truth'] is False:
            mx, tot = sizes(Path(x127panel) / 'src' / f"{r['id']}.cnf")
            rows.append(dict(id=r['id'], source='x127', policy='v7j', k=r['k'], n=r['n'], max_local=mx, total_local=tot, certified=r['v7j']['result'] == 'certified'))
    with (OUT / 'outcomes.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    for m in ('max_local', 'total_local'):
        cert = [r[m] for r in rows if r['certified']]
        unc = [r[m] for r in rows if not r['certified']]
        s[m] = dict(certified=len(cert), uncertified=len(unc), largest_certified=max(cert) if cert else None, smallest_uncertified=min(unc) if unc else None,
                    overlap=sum(1 for x in unc if x <= max(cert)) if cert else None)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
