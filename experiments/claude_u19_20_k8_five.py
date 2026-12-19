"""U19-20: T19-02's five-label construction (Golomb's argument: labels 0, q fixed; 1 or q - 1; then q - 2 or 2) for
graceful K8 (UNSAT: no perfect Golomb ruler with 8 marks; q = 28) -- T19-02's certificate() with N = 8, unchanged
otherwise. quick: RUP pre-check of lemmas A-C and the first cover2 line (v16 state); run: build, AN6 hints, hinted
check (v13_hints.check_hinted), then the array check (verify_rup_array); 2 h target for the hinted path.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_20_k8_five quick | run
Written by Opus (Claude Opus 5.5) for todo.md task U19-20.
"""
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-20-k8-five')


def main(mode):
    import experiments.claude_t19_02_k7_five as T02
    T02.N = 8
    if mode == 'quick':
        T02.quick()
        return
    import experiments.claude_an6_fast_hints as AN6
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    cnf, proof, info, _, _ = T02.certificate()
    t1 = time.process_time()
    print(json.dumps(dict(info, lines=len(proof), build_cpu=round(t1 - t0, 1))), flush=True)
    cl = [tuple(c) for c in cnf]
    hp = AN6.hint_fast(cl, [], proof)
    t2 = time.process_time()
    hk = T02.V13H.check_hinted(cl, dict(defs=[], proof=hp))
    t3 = time.process_time()
    out = dict(info, clauses=len(cnf), lines=len(proof), build_cpu=round(t1 - t0, 1), hint_gen_cpu=round(t2 - t1, 1), hinted_check=hk,
               hinted_check_cpu=round(t3 - t2, 2), within_2h=(t3 - t0) <= 7200, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str), flush=True)
    del hp
    ok, why, _ = T02.VRA.check_rup([list(c) for c in cnf], proof)
    out.update(array_check=[bool(ok), why], array_check_cpu=round(time.process_time() - t3, 1), load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
