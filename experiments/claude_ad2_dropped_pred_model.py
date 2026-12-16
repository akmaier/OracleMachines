"""AD2: SAT recovery of X253's two drop_pred ordering misses (n = 155 / 160) by building the model from the predecessor
structure while reading the bytes once -- without parsing the ~n^3 transitivity clauses.

X204.direct needs only (a) the longest clauses (the predecessor clauses, width n - 1) and (b) the binary clauses
(antisymmetry); the ternary transitivity clauses (about n^3 / 1 of the bytes) are never read by it. Route 'selective':
  read       the bytes (once)
  structure  two C-speed regular-expression passes over the bytes: binary lines '^-?d+ -?d+ 0$' and lines of length
             >= LONG bytes (the predecessor clauses: n - 2 >= 100 literals); everything else is skipped
  model      X204.direct on (long clauses + binary clauses) -- the same function and rule as the union's route
  check      the model on every clause of the original bytes (verify_model's reader + evaluation), reported
             separately; the route's answer is only trusted after it
Controls: the n = 52 ordering (renamed, UNSAT: direct must return None), and a decoy = the n = 155 drop_pred source
with one extra predecessor clause added back (UNSAT: the model must fail the check or direct must decline).
Compared with the union's path (AC5: one full parse 6.5-7.3 s, then detection) and the full-parse X204.direct.
Host load recorded (AD9).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad2_dropped_pred_model X253WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task AD2.
"""
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/ad2-dropped-pred-model')
BIN = re.compile(rb'^(-?\d+) (-?\d+) 0$', re.M)
LONG = 300


def selective(raw):
    t0 = time.process_time()
    bins = [(int(a), int(b)) for a, b in BIN.findall(raw)]
    longs = [list(map(int, ln.split()))[:-1] for ln in re.findall(rb'^[^\n]{%d,}$' % LONG, raw, re.M)]
    t1 = time.process_time()
    import experiments.claude_x204_drop_pred as X204
    model = X204.direct(longs + [list(b) for b in bins])
    t2 = time.process_time()
    return model, dict(structure=round(t1 - t0, 3), model=round(t2 - t1, 3), bins=len(bins), longs=len(longs))


def run_one(path):
    t0 = time.process_time()
    raw = Path(path).read_bytes()
    t_read = round(time.process_time() - t0, 3)
    model, st = selective(raw)
    route = round(t_read + st['structure'] + st['model'], 3)
    row = dict(file=Path(path).name, mb=round(len(raw) / 1e6, 1), read=t_read, **st, route_cpu=route, model_found=model is not None)
    t1 = time.process_time()
    cnf = VM.read_dimacs(raw)
    row['check_parse'] = round(time.process_time() - t1, 3)
    if model is not None:
        t2 = time.process_time()
        row['model_satisfies'] = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        row['check_eval'] = round(time.process_time() - t2, 3)
    return row


def main(x253work, work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    src = Path(x253work) / 'src'
    files = [src / 'ordering__155_drop_pred.cnf', src / 'ordering__160_drop_pred.cnf', src / 'ordering__52_renamed.cnf']
    # decoy: the n = 155 source with the dropped predecessor clause restored (the full ordering principle: UNSAT)
    cnf = VM.read_dimacs((src / 'ordering__155_drop_pred.cnf').read_bytes())
    import experiments.claude_x204_drop_pred as X204
    m155 = X204.direct(cnf)
    L = max(len(c) for c in cnf)
    preds = [c for c in cnf if len(c) == L]
    used = {abs(l) for c in preds for l in c}
    # the missing element's predecessor clause: the literals x(j, m) for the element m without a clause, j != m;
    # recover them from the antisymmetry partners of the home literals (as X204.direct's 'outside' partners)
    home = {l for c in preds for l in c}
    extra = sorted({-b for a, b in ((c[0], c[1]) for c in cnf if len(c) == 2) for _ in [0] if -a in home and -b not in home and abs(b) not in used} |
                   {-a for a, b in ((c[0], c[1]) for c in cnf if len(c) == 2) for _ in [0] if -b in home and -a not in home and abs(a) not in used})
    decoy = cnf + [extra]
    nv = max(abs(l) for c in decoy for l in c)
    dp = d / 'decoy_155_restored.cnf'
    dp.write_bytes((f'p cnf {nv} {len(decoy)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in decoy)).encode())
    files.append(dp)
    rows = []
    load0 = os.getloadavg()
    for f in files:
        r = run_one(f)
        rows.append(r)
        print(json.dumps(r), flush=True)
    s = dict(rows=rows, decoy_extra_clause_width=len(extra), full_parse_direct_found_155=m155 is not None, load=[load0, os.getloadavg()])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
