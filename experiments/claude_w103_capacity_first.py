"""W103: capacity-first cold route with fast emission.

W102: V81's capacity route decides 15 / 17 of V62's open W6 sources within
10 s, but V85's step order (counting, gf2, hall, lit_counting, a 2 s CDCL
slice, then a 2 s capacity slice) and V79's emitter (V74.find with the slow
capacity) leave them open in the cold run. Route here: W98's cold worker
with --plain-first -- V74.find under V81's fast capacity on the unoriented
CNF with the full 10 s (fresh process, RLIMIT_CPU = 10 s), the
certificate checked in-run (V68) and then by the standalone verifier on
the original bytes; if the plain CNF yields nothing, W98's oriented
attempts follow (W52, pigeon-first) within the same process budget.
Inputs: the W31-open UNSAT sources of W6 and W24 not certified by W100 /
W101.

Run from the repository root: python3 -m experiments.claude_w103_capacity_first W6WORKDIR W24WORKDIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task W103.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import experiments.claude_w100_unflip_heldout as W100

OUT = Path('experiments/results/w103-capacity-first')


def main(w6, w24, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    w31 = [json.loads(l) for l in open('experiments/results/w31-v85-cold-union/run.jsonl')]
    done = set()
    for p in ('experiments/results/w100-unflip-heldout/run.jsonl', 'experiments/results/w101-unflip-w6/run.jsonl'):
        for l in open(p):
            r = json.loads(l)
            if 'certified' in (r['w52_first'], r['pigeon_first']):
                done.add(r['id'])
    todo = [(r['panel'], r) for r in w31 if r['status'] != 'certified' and r['truth'] in (False, 'False')
            and r['id'] not in done]
    wd = dict(w6=w6, w24=w24)

    def one(pr):
        panel, r = pr
        res, orient, wall = W100.attempt(wd[panel], r['id'], '--plain-first')
        return dict(panel=panel, id=r['id'], group=r['aliases'][0]['group'], name=r['aliases'][0]['name'],
                    result=res, orientation=orient, wall=wall)
    rows = []
    with ThreadPoolExecutor(jobs) as ex, open(OUT / 'run.jsonl', 'w') as f:
        for row in ex.map(one, todo):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
    s = {}
    for panel in ('w6', 'w24'):
        g = [r for r in rows if r['panel'] == panel]
        s[panel] = dict(n=len(g), certified=sum(r['result'] == 'certified' for r in g),
                        results=dict(Counter(r['result'] for r in g)),
                        by_orientation=dict(Counter(r['orientation'] for r in g if r['result'] == 'certified')),
                        by_group={grp: f"{sum(r['result'] == 'certified' for r in g if r['group'] == grp)} / "
                                       f"{sum(r['group'] == grp for r in g)}" for grp in dict.fromkeys(r['group'] for r in g)})
    s['rejected'] = sum(r['result'] == 'rejected' for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
