"""T19-01: AT11's Q9 / 9 certificate with S19-04's iterated core (rounds of hint cores from all 37,612 pairs, as in
S19-04, 30 rounds -> 5,133 pairs): built with AS12's construction (n = k = 9), checked by the array v13 checker and,
with AN6's hints, by the hinted checker; lines per part and CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_01_q9_small
Written by Opus (Claude Opus 5.5) for todo.md task T19-01.
"""
from collections import Counter
from itertools import combinations
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/t19-01-q9-small')


def main():
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_an7_queens_partition as AN7
    import experiments.claude_ap6_queens_onto_er as AP6
    import experiments.claude_as12_queens_core as AS12
    for M in (AN7, AP6, AS12):
        M.n = M.k = 9
    OUT.mkdir(parents=True, exist_ok=True)

    def iter_core(sols, inter, V89):
        U = {x: i + 1 for i, x in enumerate(sols)}
        cover = [[U[x] for x in sols if x[r] == c] for r in range(9) for c in range(9)]
        core = list(inter)
        for _ in range(30):
            cl = cover + [[-U[a], -U[b]] for a, b in core]
            st, pr = V89.cdcl([list(c) for c in cl], Counter())
            hp = AN6.hint_fast([tuple(c) for c in cl], [], pr)
            used = sorted({h for _, hs in hp for h in hs if len(cover) < h <= len(cl)})
            new = [core[h - len(cover) - 1] for h in used]
            if len(new) >= len(core):
                break
            core = new
        return core
    AS12.core = iter_core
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
    out = dict(info, lines=len(proof), defs=len(defs), array_check=[bool(ok), why], array_check_cpu=round(t1 - t, 1),
               hint_gen_cpu=round(t2 - t1, 1), hinted_check=hk, hinted_check_cpu=round(t3 - t2, 2), load=os.getloadavg(),
               at11=dict(lines=317898, array_check_cpu=1872.6, hint_gen_cpu=2731.9, hinted_check_cpu=4.3))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main()
