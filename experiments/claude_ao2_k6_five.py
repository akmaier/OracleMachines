"""AO2: a checked refutation of AN2's graceful K6 within 60 s. Not the row's sorting construction: T19-02's five-label
case split (Golomb's argument, written for K7) run unchanged with N = 6 (q = 15) over the canonical source
AM10.graceful_graph(K6) -- AN2's source (7,746 clauses; equality of the clause sets is checked here).
Steps, CPU each: certificate build (lemmas A-C, covers, 720 V89 cases), verify_rup_array check (plain RUP), AN6 hints
and verify_certificate_v13_hints.check_hinted (no definitions). The total against AO2's 60 s.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao2_k6_five
Written by Opus (Claude Opus 5.5) for todo.md task AO2.
"""
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ao2-k6-five')


def main():
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import verify_rup_array as VRA
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_t19_02_k7_five as T02
    OUT.mkdir(parents=True, exist_ok=True)
    T02.N = 6
    t = time.process_time()
    cnf, proof, info, n_lemma, _ = T02.certificate()
    build = round(time.process_time() - t, 1)
    nv, E = AM10.complete(6)
    an2 = AM10.graceful_graph(nv, E)[0]
    same = sorted(tuple(sorted(c)) for c in an2) == sorted(tuple(sorted(c)) for c in cnf)
    t = time.process_time()
    ok, why, _ = VRA.check_rup([tuple(c) for c in cnf], proof)
    arr = round(time.process_time() - t, 1)
    t = time.process_time()
    hp = AN6.hint_fast([tuple(c) for c in cnf], [], proof)
    hcpu = round(time.process_time() - t, 1)
    t = time.process_time()
    hk = V13H.check_hinted([tuple(c) for c in cnf], dict(defs=[], proof=hp))
    out = dict(q=len(E), clauses=len(cnf), same_as_an2_source=same, lines=len(proof), lemma_lines=n_lemma, **info, build_cpu=build,
               array=dict(ok=bool(ok), reason=why, cpu=arr), hint_cpu=hcpu, hinted=hk, hinted_cpu=round(time.process_time() - t, 2))
    out['total_build_plus_array'] = round(build + arr, 1)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main()
