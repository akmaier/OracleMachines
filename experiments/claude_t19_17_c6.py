"""T19-17: which of AC16's 250 C6 sources (recognised by C6, no decide stage) does the union or z3 decide? Each source
(regenerated W6 bytes, SCRATCH/w6/src) under v7k23 (AE6.call, 10 s clock, v11 replay), three in parallel; sources the
union does not certify go to AG1's offline child (z3, 120 s, SAT models checked; UNSAT then V89 120 s with
verify_rup_array).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_17_c6 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-17.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/t19-17-c6')


def main(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_s19_13_c7_z3 as S13
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    led = [json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')]
    c6 = sorted(r['id'] for r in led if r['cell'] == 'C6')

    def one(sid):
        p = scratch / 'w6' / 'src' / f"{sid.split(':')[1]}.cnf"
        load = round(os.getloadavg()[0], 2)
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, sid.replace(':', '_'))
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, sid.replace(':', '_'), verifier='verifier/verify_certificate_v11.py')
        row = dict(id=sid, load=load, union=r)
        if not (r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')):
            row['offline'] = S13.one((sid, str(p)))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, c6))
    ok = lambda r: r['union']['result'] == 'certified' and str(r['union'].get('replay', '')).endswith('ok')
    off = Counter()
    for r in rows:
        if not ok(r):
            o = r['offline']
            k = o.get('result', 'error')
            off['SAT, model checked' if k == 'SAT' else 'UNSAT, V89 proof checked' if str(k).startswith('UNSAT') and o.get('checked') else 'UNSAT, unchecked' if str(k).startswith('UNSAT') else str(k)] += 1
    s = dict(c6=len(rows), union_certified=sum(ok(r) for r in rows), union_routes=dict(Counter(r['union']['route'] for r in rows if ok(r))),
             offline_on_union_misses=dict(off))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
