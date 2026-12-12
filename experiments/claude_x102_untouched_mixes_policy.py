"""X102: policies on renamed, shuffled untouched mixes (test on untouched inputs, after X89 / X93 / X99).

X89's 20 mixed weak-PHP bases (sinz/bubble, commander/adder, order/totalizer,
sinz/commander/adder, one adder among totalizers; k = 2, 3; n = 16, 32; all
UNSAT) are new to every policy. Panel: the 20 bases plus X75's transform at
seeds 102102 + i, i < 3 (80 inputs), written as a panel directory
(sources.json + src/). The row asked for v5 vs v4; v6 (X99) has since become
the best measured policy, so the pair here is v6 (X99's frozen worker) vs v5
(X93's frozen worker), which still measures v5 on these inputs. Cold,
RLIMIT_CPU = 10 s, alternating order, 3 jobs.

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x102_untouched_mixes_policy PANELDIR
Written by Opus (Claude Opus 5.5) for todo.md task X102.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import sys

import experiments.claude_w6_cold_union as W6
import experiments.claude_x75_class_invariance as X75
import experiments.claude_x89_untouched_mixes as X89

OUT = Path('experiments/results/x102-untouched-mixes-policy')
T = 3


def build(panel):
    panel = Path(panel)
    (panel / 'src').mkdir(parents=True, exist_ok=True)
    out = []
    for i, (name, k, n, cnf) in enumerate(X89.bases()):
        for seed in [None] + [102102 + t for t in range(T)]:
            c = cnf if seed is None else X75.transform(cnf, seed)
            text = W6.dimacs([list(x) for x in c]).encode()
            sid = f'{i:02d}_{seed or "base"}'
            (panel / 'src' / f'{sid}.cnf').write_bytes(text)
            out.append(dict(id=sid, sha256=hashlib.sha256(text).hexdigest(), truth=False, base=name, k=k, n=n, seed=seed,
                            aliases=[dict(name=name, group='x102', truth=False)]))
    (panel / 'sources.json').write_text(json.dumps(out, indent=1))
    return out


def main(panel):
    import experiments.claude_u1_union as U
    import experiments.claude_x93_policy_v5 as X93
    import experiments.claude_x99_policy_v6 as X99
    for m in (X99.MANIFEST, X93.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = build(panel)

    def pair(t):
        i, s = t
        row = dict(id=s['id'], truth='False')
        res = {}
        for a in (('x99', 'x93') if i % 2 == 0 else ('x93', 'x99')):
            r = X99.one_x99(panel, row) if a == 'x99' else X93.one_x93(panel, row)
            res[a] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
        return dict({k: s[k] for k in ('id', 'base', 'k', 'n', 'seed', 'sha256')}, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(base=r['base'], seed=r['seed'], v6=(r['x99']['result'], r['x99']['route'], r['x99']['cpu']),
                                  v5=(r['x93']['result'], r['x93']['route'], r['x93']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for part, g in (('bases', [r for r in rows if r['seed'] is None]), ('transformed', [r for r in rows if r['seed'] is not None]), ('all', rows)):
        plus = sum(ok(r, 'x99') and not ok(r, 'x93') for r in g)
        minus = sum(ok(r, 'x93') and not ok(r, 'x99') for r in g)
        n = plus + minus
        p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
        s[part] = dict(n=len(g), v6=sum(ok(r, 'x99') for r in g), v5=sum(ok(r, 'x93') for r in g), v6_only=plus, v5_only=minus, sign_test_p=p,
                       v6_routes=dict(Counter(r['x99']['route'] for r in g if ok(r, 'x99'))), v5_routes=dict(Counter(r['x93']['route'] for r in g if ok(r, 'x93'))),
                       wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('x93', 'x99')),
                       errors=sum(r[a]['result'] == 'error' for r in g for a in ('x93', 'x99')),
                       by_kn={f'k={k} n={n_}': dict(v6=sum(ok(r, 'x99') for r in g if (r['k'], r['n']) == (k, n_)),
                                                     v5=sum(ok(r, 'x93') for r in g if (r['k'], r['n']) == (k, n_)),
                                                     of=sum((r['k'], r['n']) == (k, n_) for r in g)) for k in (2, 3) for n_ in (16, 32)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
