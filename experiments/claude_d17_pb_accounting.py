"""D17-P**-B: source accounting. For each panel the headline count's numerator and denominator are reconstructed from
the archived results, with source ids for successes (decided and replayed / checked), failures (certified but not
replayed ok, or wrong), timeouts and missing measurements; for paired panels (ar6-v7k24, as10-up-front-100k, ac17
three arms) the actual intersections of the arms' decided sets are given; single-arm panels reconcile decided and
unresolved sets. No solver is run.
Run from the repository root: python3 -m experiments.claude_d17_pb_accounting
Written by Opus (Claude Opus 5.5) for todo.md tasks D17-P01..P09, P14, P17, P18 (column B).
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path

OUT = Path('experiments/results/d17-pb-accounting')
R = Path('experiments/results')


def ok(v):
    return v.get('result') == 'certified' and str(v.get('replay', '')).endswith('ok')


def single(panel):
    man = {m['name']: m for m in json.loads((R / panel / 'manifest.json').read_text())}
    rows = [json.loads(l) for l in (R / panel / 'eval.jsonl').open()]
    seen = Counter(r['name'] for r in rows)
    cls = {'decided': [], 'failed': [], 'timeout': [], 'declined_or_other': []}
    for r in rows:
        if ok(r):
            cls['decided' if r.get('correct', r.get('answer') == man[r['name']]['truth']) else 'failed'].append(r['name'])
        elif r['result'] == 'certified':
            cls['failed'].append(r['name'])
        elif r['result'] == 'timeout':
            cls['timeout'].append(r['name'])
        else:
            cls['declined_or_other'].append(f"{r['name']}:{r['result']}")
    headline = json.loads((R / panel / 'eval.json').read_text())
    return dict(denominator=len(man), measured=len(rows), missing=sorted(set(man) - set(seen)), duplicates=sorted(n for n, c in seen.items() if c > 1),
                numerator=len(cls['decided']), headline_decided=headline.get('decided'), **{k: sorted(v) for k, v in cls.items()})


def paired(panel, arms, key='name', first_only=True):
    rows = [json.loads(l) for l in (R / panel / 'run.jsonl').open()]
    if first_only:
        rows = [r for r in rows if not r.get('run')]
    ids = [r[key] for r in rows]
    cells = {}
    for bits in product((1, 0), repeat=len(arms)):
        k = ''.join(f"{'+' if b else '-'}{a}" for a, b in zip(arms, bits))
        cells[k] = sorted(r[key] for r in rows if all(ok(r[a]) == bool(b) for a, b in zip(arms, bits)))
    return dict(denominator=len(set(ids)), rows=len(rows), duplicates=sorted(i for i, c in Counter(ids).items() if c > 1),
                per_arm={a: sum(ok(r[a]) for r in rows) for a in arms},
                timeouts={a: sorted(r[key] for r in rows if r[a]['result'] == 'timeout') for a in arms},
                cells={k: dict(count=len(v), ids=v) for k, v in cells.items()})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for p in ('ak4-queens-colouring', 'ak12-graceful-cycles', 'am4-knights-tour', 'ao11-costas', 'ap4-nonogram', 'as8-skyscrapers-large'):
        res[p] = single(p)
    rows = [json.loads(l) for l in (R / 'ac17-lineages/eval.jsonl').open()]
    arms = ('v7k23', 'v7j', 'v7k23t')
    cells = {}
    for bits in product((1, 0), repeat=3):
        k = ''.join(f"{'+' if b else '-'}{a}" for a, b in zip(arms, bits))
        cells[k] = sorted(r['name'] for r in rows if all(ok(r[a]) == bool(b) for a, b in zip(arms, bits)))
    res['ac17-lineages'] = dict(denominator=len(rows), per_arm={a: sum(ok(r[a]) for r in rows) for a in arms},
                                cells={k: dict(count=len(v), ids=v) for k, v in cells.items()},
                                wrong=sum(ok(r[a]) and not r[a].get('correct', True) for r in rows for a in arms))
    res['ar6-v7k24'] = paired('ar6-v7k24', ('v7k24', 'v7k23'))
    res['as10-up-front-100k'] = paired('as10-up-front-100k', ('v7k25g', 'v7k23'), first_only=False)
    a8 = json.loads((R / 'aq8-magic-lux/run.json').read_text())
    res['aq8-magic-lux'] = dict(denominator=1, route=a8['route']['result'], route_cpu=a8['route']['cpu'], union=a8['union']['result'],
                                numerator_route=int(a8['route']['result'] == 'SAT'), numerator_union=int(a8['union']['result'] == 'certified'))
    a3 = json.loads((R / 'at3-costas-prefix/run.json').read_text())
    res['at3-costas-prefix'] = dict(denominator=len(a3['rows']), numerator=sum(r['result'] == 'UNSAT' and r['check'] for r in a3['rows']),
                                    rows=[(r['n'], r['result'], r['lines'], r['check']) for r in a3['rows']])
    a8i = json.loads((R / 'at8-latin-incremental/run.json').read_text())
    res['at8-latin-incremental'] = dict(denominator=a8i['sources'], numerator=a8i['sat'],
                                        not_sat=[(r['n'], r['k'], r['result']) for r in a8i['rows'] if r['result'] != 'SAT'])
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, json.dumps({x: (y if not isinstance(y, (list, dict)) or len(json.dumps(y)) < 120 else '…') for x, y in v.items()}))


if __name__ == '__main__':
    main()
