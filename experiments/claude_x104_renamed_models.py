"""X104: hole-guided models (X88) under full renamings (SAT witness, after X88 / X92).

X88 used source bytes only. Inputs: W24's 36 totalizer sources (18 SAT, 18
UNSAT siblings) and W6's wphp SAT siblings of the tree-like families X88
covers (wphp_sinz_sat, wphp_totalizer_sat, wphp_bubble_sat,
wphp_commander_sat), each untransformed and with X75's transform at seeds
104104 + i, i < T (variable permutation, sign flips, clause shuffle). A
renaming preserves satisfiability, so the transformed truth is the source's.
X88's worker runs frozen, cold, RLIMIT_CPU = 10 s, 2 jobs; every model is
checked by verify_model.py on the transformed bytes. X88 groups holes by
v4 canon_signed for its capacity probe, so classes may split under shuffles
(one probe per hole); this is reported.

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x104_renamed_models W24DIR W6DIR WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X104.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import experiments.claude_w6_cold_union as W6
import experiments.claude_x75_class_invariance as X75
import experiments.claude_x88_counter_model as X88

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x104-renamed-models')
T = 5
W6_FAMS = ('wphp_sinz_sat', 'wphp_totalizer_sat', 'wphp_bubble_sat', 'wphp_commander_sat')


def main(w24, w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'models').mkdir(exist_ok=True)
    items = []
    for panel, d, keep in (('w24', w24, lambda n: 'totalizer' in n),
                           ('w6', w6, lambda n: any(n.startswith(f + '_') for f in W6_FAMS))):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            name = (s.get('aliases') or [{}])[0].get('name', '')
            if not keep(name):
                continue
            path = Path(d) / 'src' / f"{s['id']}.cnf"
            base = dict(panel=panel, id=s['id'], name=name, truth=s.get('truth'))
            items.append(dict(base, seed=None, path=str(path), sha256=s['sha256']))
            cnf = [tuple(c) for c in VM.read_dimacs(path.read_bytes())]
            for i in range(T):
                t = X75.transform(cnf, 104104 + i)
                text = W6.dimacs([list(c) for c in t]).encode()
                p = work / 'src' / f"{panel}_{s['id']}_{104104 + i}.cnf"
                p.write_bytes(text)
                items.append(dict(base, seed=104104 + i, path=str(p), sha256=hashlib.sha256(text).hexdigest()))

    def one(it):
        return dict({k: v for k, v in it.items() if k != 'path'}, x88=X88.call(Path(it['path']), work / 'models'))
    rows = []
    with ThreadPoolExecutor(2) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    s = {}
    for part, g in (('untransformed', [r for r in rows if r['seed'] is None]), ('transformed', [r for r in rows if r['seed'] is not None])):
        sat = [r for r in g if r['truth'] is True]
        uns = [r for r in g if r['truth'] is False]
        s[part] = dict(sat=len(sat), models=sum(r['x88']['result'] == 'model' for r in sat),
                       sat_results=dict(Counter(r['x88']['result'] for r in sat)),
                       unsat=len(uns), unsat_models=sum(r['x88']['result'] == 'model' for r in uns),
                       unsat_results=dict(Counter(r['x88']['result'] for r in uns)),
                       rejected=sum(r['x88']['result'] == 'rejected' for r in g),
                       sat_cpu_median=med([r['x88']['cpu'] for r in sat if r['x88']['result'] == 'model']),
                       capacity_classes=dict(Counter(r['x88'].get('classes') for r in sat)),
                       models_by_family={fam: sum(r['x88']['result'] == 'model' for r in sat if r['name'].startswith(fam))
                                         for fam in ('totalizer',) + W6_FAMS})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
