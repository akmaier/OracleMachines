"""AT11: AS12's construction for Q9 at 9 colours (UNSAT: the queens graph Q_n is n-colourable only for n = 1, 5 mod 6) --
ER onto lemmas (AP6), class lemmas over the 352 9-queens solutions, cover lemmas, disjointness lemmas for an
unsatisfiable core of the exact cover (AS12) -- built with n = k = 9 in AN7, AP6 and AS12 (module globals), checked by
the array v13 checker and, with AN6's hints, by the hinted checker; sizes and CPU reported.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at11_queens9
Written by Opus (Claude Opus 5.5) for todo.md task AT11.
"""
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/at11-queens9')


def main():
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_an7_queens_partition as AN7
    import experiments.claude_ap6_queens_onto_er as AP6
    import experiments.claude_as12_queens_core as AS12
    for M in (AN7, AP6, AS12):
        M.n = M.k = 9
    OUT.mkdir(parents=True, exist_ok=True)
    assert len(AN7.solutions()) == 352
    cnf, defs, proof, info = AS12.certificate()
    print(json.dumps(dict(info, lines=len(proof), defs=len(defs))), flush=True)
    cl = [tuple(c) for c in cnf]
    t = time.process_time()
    ok, why = AS12.V13A.check_extended(cl, dict(defs=defs, proof=proof))
    t1 = time.process_time()
    print(json.dumps(dict(array=[ok, why], cpu=round(t1 - t, 1))), flush=True)
    hp = AN6.hint_fast(cl, defs, proof)
    t2 = time.process_time()
    hk = AS12.V13H.check_hinted(cl, dict(defs=defs, proof=hp))
    t3 = time.process_time()
    out = dict(info, clauses=len(cnf), defs=len(defs), lines=len(proof), array_check=[bool(ok), why], array_check_cpu=round(t1 - t, 1),
               hint_gen_cpu=round(t2 - t1, 1), hinted_check=hk, hinted_check_cpu=round(t3 - t2, 2), load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main()
