"""Z20-09 follow-up (run after the frozen repair run, on its eight unrepaired logs): replay a complete z3 log, mapped by
iso() as in W20-04, through verifier v21's check_drup in-process twice -- with z3's deletions and with every deletion step
dropped (deletions only shrink the clause set, so a deletion-free DRUP replay checks a stronger claim per lemma).
Run from the repository root (scratchpad venv2's Python): python3 experiments/claude_z20_09_no_deletions.py SCRATCH ID [ID ...]
Written by Opus (Claude Opus 5.5) for todo.md task Z20-09.
"""
import sys, json
sys.path.insert(0, 'verifier')
import verify_model as VM, verify_certificate_v21 as V21
from pathlib import Path
import experiments.claude_u19_21_c7_z3_bve as U
S = sys.argv[1]
for sid in sys.argv[2:]:
    cnf = [tuple(c) for c in VM.read_dimacs(Path(f'{S}/w6/src/{sid}.cnf').read_bytes())]
    steps, inputs = [], []
    for ln in open(f'{S}/y2008/{sid}.drat'):
        p = ln.split()
        if not p:
            continue
        if p[0] == 'i':
            inputs.append([int(x) for x in p[1:-1]])
        elif p[0] == 'd':
            steps.append(('d', [int(x) for x in p[1:-1]]))
        else:
            steps.append(('a', [int(x) for x in p[:-1]]))
    ded = [list(c) for c in dict.fromkeys(tuple(sorted(c)) for c in cnf)]
    pi = U.iso(ded, inputs)
    m = lambda c: [pi[abs(l)] * (1 if l > 0 else -1) for l in c]
    st = [(k, m(c)) for k, c in steps]
    print(json.dumps(dict(id=sid, adds=sum(k == 'a' for k, _ in st), dels=sum(k == 'd' for k, _ in st),
                          with_del=list(V21.check_drup(cnf, st)[:2]), without_del=list(V21.check_drup(cnf, [x for x in st if x[0] == 'a'])[:2]))), flush=True)
