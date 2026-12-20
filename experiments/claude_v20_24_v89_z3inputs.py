"""V20-24: does V89 refute U19-21's three z3-only C7 refutations (03161, 03117, 02780) at 3,600 s when run on the
formula z3 logs as its input instead of the raw source?
V20-03 found: for 03161 and 03117 z3's logged inputs are the source with its exact duplicate clauses removed (03161 under
the identity map); for 02780 z3 logs a simplified (strengthened, 14 more units) and renumbered formula with no full map
back. So the runs are:
  03161, 03117   V89 on the deduplicated source (first occurrences kept, order kept), 3,600 s slice; UNSAT: the proof
                 checked by verify_rup_array on the ORIGINAL source (duplicates do not affect RUP)
  02780          V89 on z3's logged input clauses (from the V20-03 log in WORK, 'i' lines), 3,600 s slice; UNSAT is
                 recorded but not a checked artifact for the source (no map; the inputs are z3-derived)
Three processes at a time; CPU, verdict, proof lines per source.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_24_v89_z3inputs W6DIR V2003_WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-24.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-24-v89-z3inputs')
CAP = 3600.0


def child(sid, w6, v2003):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_rup_array as VRA
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    src = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f'{sid}.cnf').read_bytes())]
    if sid == '02780':
        f = [[int(x) for x in ln.split()[1:-1]] for ln in open(Path(v2003) / '02780.drat') if ln.startswith('i ')]
        kind = 'z3 inputs (simplified, renumbered)'
    else:
        f = [list(c) for c in dict.fromkeys(tuple(c) for c in src)]
        kind = 'deduplicated source'
    out = dict(id=sid, formula=kind, clauses=len(f), source_clauses=len(src))
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in f], Counter()), CAP)
    except V93.Slice:
        r = None
    out.update(v89=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 1))
    if r and r[0] == 'UNSAT':
        out['lines'] = len(r[1])
        if sid != '02780':
            proof = [list(c) for c in r[1]]
            t = time.process_time()
            ok, why, _ = VRA.check_rup(src, proof if proof and proof[-1] == [] else proof + [[]])
            out.update(checked_on_source=bool(ok), reason=why, check_cpu=round(time.process_time() - t, 1))
    print(json.dumps(out), flush=True)


def main(w6, v2003):
    OUT.mkdir(parents=True, exist_ok=True)

    def one(sid):
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_v20_24_v89_z3inputs', 'child', sid, w6, v2003], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        r = ev[-1] if ev else dict(id=sid, error=pr.stderr[-300:])
        print(json.dumps(r), flush=True)
        return r
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, ['03161', '03117', '02780']))
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(sys.argv[1], sys.argv[2])
