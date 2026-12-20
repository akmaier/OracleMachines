"""L20-14: what separates z3's logged input from the unit-simplified source for the 6 logs that still do not map
(K20-09: 02712, 02812, 03289, 03209, 02762, 02780)? Read-only classification. Per log: the deduplicated logged input I
(sorted literal tuples of the 'i' lines) and the source simplified by its top-level unit closure (K20-09's 'units kept'
candidate) S; |I|, |S|, clause-length histograms of both; variables used; and whether the multiset of clause lengths
matches. Since the variable numbering differs, the comparison is by shape: length histogram differences point to
removed clauses (S has more of a length), added clauses (I has more), or shortened ones (mass moved to shorter lengths);
a variable-count difference points to eliminated variables (BVE) or introduced ones.
Run from the repository root: python3 -m experiments.claude_l20_14_z3_extra W6DIR Y2008DIR K2008LOGDIR
Written by Opus (Claude Opus 5.5) for todo.md task L20-14.
"""
from collections import Counter
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/l20-14-z3-extra')


def main(w6, y2008, k2008):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid, d in (('02712', y2008), ('02812', y2008), ('03289', y2008), ('03209', y2008), ('02762', y2008), ('02780', k2008)):
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f'{sid}.cnf').read_bytes())]
        val, changed = {}, True
        while changed:
            changed = False
            for c in cnf:
                if any(val.get(abs(l)) == (l > 0) for l in c):
                    continue
                free = [l for l in c if abs(l) not in val]
                if len(free) == 1:
                    val[abs(free[0])] = free[0] > 0
                    changed = True
        simp = set()
        for c in cnf:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            simp.add(tuple(sorted(set(l for l in c if abs(l) not in val))))
        simp |= {(v if b else -v,) for v, b in val.items()}
        inp = set()
        with open(Path(d) / f'{sid}.drat') as f:
            for ln in f:
                if ln.startswith('i '):
                    inp.add(tuple(sorted(set(int(x) for x in ln.split()[1:-1]))))
                elif inp and not ln.startswith('i '):
                    break
        hs, hi = Counter(len(c) for c in simp), Counter(len(c) for c in inp)
        vs, vi = len({abs(l) for c in simp for l in c}), len({abs(l) for c in inp for l in c})
        diff = {L: hi.get(L, 0) - hs.get(L, 0) for L in sorted(set(hs) | set(hi)) if hi.get(L, 0) != hs.get(L, 0)}
        row = dict(id=sid, source_clauses=len(cnf), units=len(val), simplified=len(simp), logged=len(inp), vars_simplified=vs, vars_logged=vi,
                   length_hist_simplified=dict(sorted(hs.items())), length_hist_logged=dict(sorted(hi.items())), length_diff_logged_minus_simplified=diff)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
