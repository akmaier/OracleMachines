"""Y20-18: which sources of S19-13's 200-source C7 sample does the frozen union actually miss? (W20 correction: the seven
V20-11 examined, and U19-21's three z3-only refutations, are all decided by v7k23.)
v7k23 (experiments.claude_x257_cdcl_first) on every sampled W6 source (original bytes, SCRATCH/w6/src), one AE6.call
each (10 s clock), three at a time, certified artifacts replayed by v11 (separate process); truth and names from W6's
sources.json read only for scoring. Reported: decided / missed counts, misses by lineage (name prefix), routes, 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_18_c7_union SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-18.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import sys

OUT = Path('experiments/results/y20-18-c7-union')


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ids = [r['id'].split(':')[1] for r in json.loads(Path('experiments/results/s19-13-c7-z3/run.json').read_text())['rows']]

    def one(i):
        r = AE6.call('experiments.claude_x257_cdcl_first', Path(scratch) / 'w6' / 'src' / f'{i}.cnf', work, i)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(work, i, verifier='verifier/verify_certificate_v11.py')
        r.update(id=i, load=round(os.getloadavg()[0], 1))
        print(json.dumps(r), flush=True)
        return r
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, ids))
    src = {r['id']: r for r in json.loads((Path(scratch) / 'w6' / 'sources.json').read_text())}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    lin = lambda name: re.sub(r'[_]?\d+(_\d+)*$', '', name)
    for r in rows:
        r['truth'] = src[r['id']]['truth']
        r['name'] = src[r['id']]['aliases'][0]['name']
    miss = [r for r in rows if not ok(r)]
    s = dict(sources=len(rows), decided=sum(ok(r) for r in rows), missed=len(miss),
             wrong=[r['id'] for r in rows if ok(r) and r.get('answer') != r['truth']],
             routes=dict(Counter(r['route'] for r in rows if ok(r))), misses_by_lineage=dict(Counter(lin(r['name']) for r in miss).most_common()),
             misses_by_truth=dict(Counter(str(r['truth']) for r in miss)), load_end=os.getloadavg(), rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
