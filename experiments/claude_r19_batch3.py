"""R19 batch 3 (needs the regenerated W6 bytes, SCRATCH/w6/src).
  R19-13  AC16's slowest sub-cap non-member (w6:02907, C5 at 3.59 s): AG2.one (ag2-1 ledger) at caps 5 s and 60 s.
  R19-14  AG1's z3 UNSAT labels marked unchecked (eight complement rows: 02186, 02188, 02189, 02235, 02774, 02776,
          03201, 03231): V89 in a 600 s slice on the original bytes, proof written as oracle-cert-1 and checked by v11.
  R19-22  AG1's controls 00582 (SAT) and 02484 (UNSAT) under AG1's three arms, one AE6.call each, v11 / verify_model
          replay, load recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_batch3 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks R19-13, R19-14, R19-22.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/r19-batch3')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_ag2_cap_ledger as AG2
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x207_replay_v8 as R
    from experiments.claude_r19_batch1 import cert, v11
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    w6 = scratch / 'w6' / 'src'
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    res = {}
    raw = (w6 / '02907.cnf').read_bytes()
    srcs = {s['id']: s for s in json.loads((scratch / 'w6' / 'sources.json').read_text())}
    res['R19-13'] = [dict(cap=cap, **{k: v for k, v in AG2.one(('w6:02907', raw.hex(), srcs['02907']['truth'], cap)).items() if k in ('member', 'mcpu', 'cell', 'decision', 'verdict')})
                     for cap in (5.0, 60.0)]
    print('R19-13', [(r['cap'], r['member']['C5'], r['mcpu']['C5'], r['cell']) for r in res['R19-13']], flush=True)
    out = []
    for i in ('02186', '02188', '02189', '02235', '02774', '02776', '03201', '03231'):
        raw = (w6 / f'{i}.cnf').read_bytes()
        assert hashlib.sha256(raw).hexdigest() == led[i]['sha256']
        cnf = [list(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 600.0)
        except V93.Slice:
            r = None
        row = dict(id=i, name=led[i]['name'], v89=r[0] if r else 'timeout', v89_cpu=round(time.process_time() - t, 1))
        if r and r[0] == 'UNSAT':
            row.update(lines=len(r[1]), v11=v11(cert(work, f'z3_{i}', raw, r[1])))
        out.append(row)
        print('R19-14', json.dumps(row), flush=True)
    res['R19-14'] = out
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    out = []
    for i in ('00582', '02484'):
        for a, mod in ARMS.items():
            load = round(os.getloadavg()[0], 2)
            r = AE6.call(mod, w6 / f'{i}.cnf', certs, f'{i}__{a}')
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f'{i}__{a}', verifier='verifier/verify_certificate_v11.py')
            out.append(dict(id=i, arm=a, load=load, ag1=led[i]['portfolio'][a]['result'], **r))
    res['R19-22'] = out
    print('R19-22', [(x['id'], x['arm'], x['result'], x['route'], x['cpu'], x.get('replay')) for x in out], flush=True)
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
