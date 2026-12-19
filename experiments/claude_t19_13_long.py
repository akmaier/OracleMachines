"""T19-13: S19-13's 9 unknown and 4 z3-UNSAT-unchecked C7 sources (w6 ids from S19-13's rows), V89 in a 3,600 s slice
each (three at a time, separate processes); SAT models checked by verify_model, UNSAT proofs by verify_rup_array.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_13_long SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task T19-13.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/t19-13-long')
CODE = ('import sys, json, time; sys.path.insert(0, "."); sys.path.insert(0, "verifier")\n'
        'from collections import Counter\n'
        'import verify_model as VM, verify_rup_array as VRA\n'
        'import experiments.claude_v89_fast_cdcl as V89, experiments.claude_v93_cdcl_slice as V93\n'
        'cnf = [list(c) for c in VM.read_dimacs(open(sys.argv[1], "rb").read())]\n'
        't = time.process_time()\n'
        'try:\n    r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 3600.0)\nexcept V93.Slice:\n    r = None\n'
        'cpu = round(time.process_time() - t, 1)\n'
        'chk = None\n'
        'if r and r[0] == "SAT":\n    chk = all(any(r[1].get(abs(l)) == (l > 0) for l in c) for c in cnf)\n'
        'elif r and r[0] == "UNSAT":\n    chk = bool(VRA.check_rup(cnf, r[1])[0])\n'
        'print(json.dumps(dict(v89=r[0] if r else "timeout", cpu=cpu, checked=chk, lines=len(r[1]) if r and r[0] == "UNSAT" else None)))')


def one(it):
    sid, prior, path = it
    pr = subprocess.run([sys.executable, '-c', CODE, path], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    r = dict(id=sid, s19_13=prior, **(ev[-1] if ev else dict(v89='error')))
    print(json.dumps(r), flush=True)
    return r


def main(scratch):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = json.loads(Path('experiments/results/s19-13-c7-z3/run.json').read_text())['rows']
    sel = [r for r in rows if r.get('result') == 'unknown (120 s)' or (str(r.get('result', '')).startswith('UNSAT') and not r.get('checked'))]
    items = [(r['id'], r['result'], str(Path(scratch) / 'w6' / 'src' / f"{r['id'].split(':')[1]}.cnf")) for r in sel]
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, items))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
