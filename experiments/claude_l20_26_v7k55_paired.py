"""v7k55 vs v7k23 paired on the W6 sources lost in L20-24 / L20-25 (follow-up of L20-24): the 25 sources v7k54 lost
against x238's v7k18a record plus v7k55's 2 same-day losses (02503, 02630) -- 27 sources, three calls per arm,
alternating order, one AE6.call each (10 s clock), load before each call, replay with checker CPU through the v26 / v11
dispatcher. Separates variant from load: a source v7k23 decides here and v7k55 does not is a v7k55 loss; a source
neither decides at this load is a load / clock-edge case. FROZEN HERE BEFORE THE RUN.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_26_v7k55_paired SCRATCH WORK
Written by Opus (Claude Opus 5.5) as a follow-up of todo.md task L20-24.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-26-v7k55-paired')
ARMS = {'v7k55': 'experiments.claude_l20_25_v7k55_w6', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_k20_26_rereplay as RR
    S, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    l24 = json.loads(Path('experiments/results/l20-24-v7k54-w6/run.json').read_text())['only_v7k18a']
    ids = sorted(set(l24) | {'02503', '02630'})
    jobs = [(i, j) for i in ids for j in range(3)]

    def one(job):
        i, j = job
        row = dict(id=i, run=j)
        for a in (('v7k55', 'v7k23') if (j + int(i)) % 2 == 0 else ('v7k23', 'v7k55')):
            tag = f'{i}_{j}__{a}'
            load = round(os.getloadavg()[0], 1)
            r = AE6.call(ARMS[a], S / 'w6' / 'src' / f'{i}.cnf', certs, tag)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'], r['checker_cpu'], r['checker'] = RR.disp(certs, tag)
            for q in certs.glob(f'{tag}.*'):
                q.unlink()
            row[a] = dict(load=load, **r)
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, jobs))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    per = {}
    for i in ids:
        rs = [r for r in rows if r['id'] == i]
        per[i] = {a: sum(ok(r[a]) for r in rs) for a in ARMS}
    s = dict(sources=len(ids), calls=len(rows), decided_calls={a: sum(ok(r[a]) for r in rows) for a in ARMS},
             v7k55_loses=[i for i, p in per.items() if p['v7k23'] >= 2 and p['v7k55'] == 0],
             v7k55_gains=[i for i, p in per.items() if p['v7k55'] >= 2 and p['v7k23'] == 0],
             neither=[i for i, p in per.items() if p['v7k55'] == 0 and p['v7k23'] == 0], per_source=per)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
