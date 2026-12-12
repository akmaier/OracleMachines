"""X92: W116 tree recognition under full renamings (test on untouched inputs, after W116 / X75).

W116 saw W114's sources only in source clause order, with W114's signed
renaming. Here X75's transform (a random permutation of the variable
indices, a random sign flip per variable, a random clause order; literal
order within clauses kept) with seeds 92092 + i, i < T, is applied to W114's
30 sources and W24's 18 UNSAT totalizer sources. A renaming preserves
satisfiability, so the transformed truth is the source's (UNSAT); the
transform is checked to be a bijection on variables and clauses.
W116's worker runs unchanged, cold, RLIMIT_CPU = 10 s, on every transformed
input and once on each untransformed source in the same run (2 jobs).

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x92_w116_renamed W114DIR W24DIR WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X92.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import experiments.claude_w116_tree_recognition as W116
import experiments.claude_w6_cold_union as W6
import experiments.claude_x75_class_invariance as X75

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x92-w116-renamed')
T = 5


def main(w114, w24, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = []
    for panel, d, keep in (('w114', w114, lambda s: True),
                           ('w24', w24, lambda s: 'totalizer' in s['aliases'][0].get('name', '') and s.get('truth') is False)):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            if not keep(s):
                continue
            path = Path(d) / 'src' / f"{s['id']}.cnf"
            cnf = [tuple(c) for c in VM.read_dimacs(path.read_bytes())]
            base = dict(panel=panel, id=s['id'], name=s['aliases'][0]['name'], truth=s.get('truth'), source_sha256=s['sha256'])
            items.append(dict(base, seed=None, path=str(path), sha256=s['sha256']))
            for i in range(T):
                seed = 92092 + i
                t = X75.transform(cnf, seed)
                assert len(t) == len(cnf) and sorted(map(len, t)) == sorted(map(len, cnf))
                assert len({abs(l) for c in t for l in c}) == len({abs(l) for c in cnf for l in c})
                text = W6.dimacs([list(c) for c in t]).encode()
                p = work / 'src' / f"{panel}_{s['id']}_{seed}.cnf"
                p.write_bytes(text)
                items.append(dict(base, seed=seed, path=str(p), sha256=hashlib.sha256(text).hexdigest()))

    def one(it):
        return dict({k: v for k, v in it.items() if k != 'path'}, w116=W116.call(Path(it['path']), work / 'certs'))
    rows = []
    with ThreadPoolExecutor(2) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(panel=r['panel'], name=r['name'], seed=r['seed'], result=r['w116']['result'], stage=r['w116'].get('stage'),
                                  reason=(r['w116'].get('reason') or '')[:60], cpu=r['w116']['cpu'])), flush=True)
    ok = lambda r: r['w116']['result'] == 'certified'
    s = {}
    for panel in ('w114', 'w24'):
        g = [r for r in rows if r['panel'] == panel]
        tr = [r for r in g if r['seed'] is not None]
        s[panel] = dict(sources=sum(r['seed'] is None for r in g), untransformed=sum(ok(r) for r in g if r['seed'] is None),
                        transformed=len(tr), transformed_certified=sum(ok(r) for r in tr),
                        rejected=sum(r['w116']['result'] == 'rejected' for r in g), wrong=sum(ok(r) and r['truth'] is True for r in g),
                        by_result=dict(Counter(r['w116']['result'] if ok(r) or r['w116']['result'] != 'declined'
                                               else f"declined:{r['w116'].get('stage')}" for r in tr)),
                        lost_by_name={n: sum(not ok(r) for r in tr if r['name'] == n) for n in sorted({r['name'] for r in tr})
                                      if any(not ok(r) for r in tr if r['name'] == n)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
