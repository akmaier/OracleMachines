"""W105: cold route that picks plain or oriented first.

W103's capacity-first route searches the plain CNF first and wastes the
budget on signed renamings (W104: no hole structure until oriented);
W100's route orients first and wastes it on originals. Rule (W98 worker,
--auto): V74's dry pass on the plain CNF (W102's recording pass); if it
finds >= 3 hole components, search the plain CNF first, else orient first
(W52, then pigeon-first). Cold protocol: fresh process, RLIMIT_CPU = 10 s,
certificate checked by the standalone verifier on the original bytes.
Inputs: every W31-open UNSAT source of W6 and W24. Reported: certified by
this route alone, and the union with W100 / W101 / W103.

Run from the repository root: python3 -m experiments.claude_w105_auto_route W6WORKDIR W24WORKDIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task W105.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

import experiments.claude_w100_unflip_heldout as W100

OUT = Path('experiments/results/w105-auto-route')


def earlier():
    got = set()
    for p in ('experiments/results/w100-unflip-heldout/run.jsonl', 'experiments/results/w101-unflip-w6/run.jsonl'):
        for l in open(p):
            r = json.loads(l)
            if 'certified' in (r['w52_first'], r['pigeon_first']):
                got.add(r['id'])
    for l in open('experiments/results/w103-capacity-first/run.jsonl'):
        r = json.loads(l)
        if r['result'] == 'certified':
            got.add(r['id'])
    return got


def main(w6, w24, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    w31 = [json.loads(l) for l in open('experiments/results/w31-v85-cold-union/run.jsonl')]
    todo = [(r['panel'], r) for r in w31 if r['status'] != 'certified' and r['truth'] in (False, 'False')]
    wd = dict(w6=w6, w24=w24)
    prev = earlier()

    def one(pr):
        panel, r = pr
        res, orient, wall = W100.attempt(wd[panel], r['id'], '--auto')
        return dict(panel=panel, id=r['id'], group=r['aliases'][0]['group'], result=res, orientation=orient, wall=wall,
                    earlier=r['id'] in prev)
    rows = []
    with ThreadPoolExecutor(jobs) as ex, open(OUT / 'run.jsonl', 'w') as f:
        for row in ex.map(one, todo):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
    s = {}
    for panel in ('w6', 'w24'):
        g = [r for r in rows if r['panel'] == panel]
        s[panel] = dict(n=len(g), auto=sum(r['result'] == 'certified' for r in g), earlier_union=sum(r['earlier'] for r in g),
                        union=sum(r['result'] == 'certified' or r['earlier'] for r in g),
                        auto_only=sum(r['result'] == 'certified' and not r['earlier'] for r in g),
                        earlier_only=sum(r['earlier'] and r['result'] != 'certified' for r in g),
                        results=dict(Counter(r['result'] for r in g)),
                        by_orientation=dict(Counter(r['orientation'] for r in g if r['result'] == 'certified')))
    s['rejected'] = sum(r['result'] == 'rejected' for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
