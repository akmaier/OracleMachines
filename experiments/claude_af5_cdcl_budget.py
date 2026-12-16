"""AF5: are the 18 W6 sources still undecided after AE5 + AF6 budget-bound rather than structure-bound? Plain V89 CDCL
with a 60 s CPU budget per source (V93 slice), every SAT model checked on the clauses and every UNSAT learned-clause
proof checked by check_rup on the source (the check is timed separately and capped at 300 s).
Sources: AD5's undecided list minus the 12 certified by AE3 / AE5 / AF6. Host load recorded (AD9).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af5_cdcl_budget W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AF5.
"""
from collections import Counter
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
OUT = Path('experiments/results/af5-cdcl-budget')
DONE = {'02535', '02583', '02807', '02871', '02895', '02903', '02910', '02532', '02534', '02526', '02524', '02542'}


def one(item):
    sid, name, truth, path = item
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_certificate as VC
    import verify_model as VM
    cnf = [list(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 60.0)
        st, ev = r if r is not None else ('timeout', None)       # run_slice returns None on expiry
    except (V93.Slice, TimeoutError):
        st, ev = 'timeout', None
    except Exception as e:
        st, ev = f'error {type(e).__name__}', None
    row = dict(id=sid, name=name, truth=truth, result=st, cpu=round(time.process_time() - t0, 2))
    t1 = time.process_time()
    if st == 'SAT':
        row['checked'] = all(any(ev.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    elif st == 'UNSAT':
        try:
            ok = V93.run_slice(lambda: VC.check_rup(VC.normalize(cnf), ev)[0], 300.0)
            row['checked'] = bool(ok)
        except (V93.Slice, TimeoutError):
            row['checked'] = 'check timeout (300 s)'
        row['lines'] = len(ev)
    row['check_cpu'] = round(time.process_time() - t1, 2)
    return row


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    und = json.load(open('experiments/results/ad5-complement-audit/run.json'))['undecided_list']
    items = [(u['id'], u['name'], u['truth'], str(Path(w6) / 'src' / f"{u['id']}.cnf")) for u in und if u['id'] not in DONE]
    load0 = os.getloadavg()
    with Pool(3, maxtasksperchild=1) as pool:
        rows = []
        for r in pool.imap_unordered(one, items):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: r['id'])
    dec = [r for r in rows if r['result'] in ('SAT', 'UNSAT') and r.get('checked') is True]
    s = dict(sources=len(rows), decided_checked=len(dec), half=len(rows) / 2, by_truth=dict(Counter(r['truth'] for r in dec)),
             remaining=[(r['id'], r['name'], r['truth'], r['result']) for r in rows if r not in dec],
             rows=rows, load=[load0, os.getloadavg()])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
