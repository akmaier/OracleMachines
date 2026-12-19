"""U19-11: Mycielski M9 at 8 colours (chi - 1) with hinted checking only.
Source as T19-18 / U19-10: AH4.mycielski(9), AH4.colouring(..., 8), blinded with seed 't19-18:blind:' + canonical hash,
recognized by AK6.
  AK6's certificate   sizes counted exactly without materialising it (the loop structure of AK6.certificate replayed
                      with counts: per branch of a level with m colours and copy C, 2|C|(m-1) definitions and
                      |C|(1 + 3 C(m-1, 2)) + 3|E_C|(m-1) + 1 lines; one line per leaf); checked against the
                      materialised certificate for M4..M8. If its definitions exceed v13's limit (2,000,000) it is not
                      a valid v13 certificate at M9 and is not built; otherwise, with the argument 'ak6', it is built
                      and hinted / hint-checked after the merged one (separate stage, results under 'ak6_m9').
  merged certificate  U19-10's construction, built, AN6 hints, v13_hints.check_hinted (no unhinted v13 run); CPU and
                      max RSS of the process recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_11_m9 [merged] [ak6]
Written by Opus (Claude Opus 5.5) for todo.md task U19-11.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import resource
import sys
import time

OUT = Path('experiments/results/u19-11-m9')


def source(i):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak6_mycielski_route as AK6
    n, E = AH4.mycielski(i)
    cnf = AH4.colouring(n, E, i - 1)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    b = [tuple(c) for c in AC17.blind(cnf, f't19-18:blind:{ch}')]
    st, _ = AK6.colouring_structure(b)
    rec, why = AK6.recognize(b)
    return n, E, b, st[1], rec, why


def count_ak6(rec, adj):
    levels, k = rec['levels'], rec['k']
    defs = lines = 0
    branches, m = 1, k
    for z, C, sh in levels:
        Cs = sorted(C)
        e = sum(1 for v, w in combinations(Cs, 2) if w in adj[v])
        per_d = 2 * len(Cs) * (m - 1)
        per_l = len(Cs) * (1 + 3 * (m - 1) * (m - 2) // 2) + 3 * e * (m - 1)
        defs += branches * m * per_d
        lines += branches * (m * per_l + 1)                 # m children's lemmas, then the level's guard line
        branches *= m
        m -= 1
    return defs, lines + branches                           # one line per leaf (K_2 reached)


def hinted(b, defs, proof):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_an6_fast_hints as AN6
    t = time.process_time()
    hp = AN6.hint_fast(b, defs, proof)
    t1 = time.process_time()
    hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
    return dict(hint_gen_cpu=round(t1 - t, 1), hinted=hk, hinted_cpu=round(time.process_time() - t1, 2),
                max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20))


def main(stages):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_u19_10_merged_lift as U10
    OUT.mkdir(parents=True, exist_ok=True)
    out = dict(count_check={})
    for i in range(4, 9):
        n, E, b, adj, rec, why = source(i)
        AK6.ADJ = adj
        d, p = AK6.certificate(rec, max(abs(l) for c in b for l in c))
        out['count_check'][f'M{i}'] = dict(counted=count_ak6(rec, adj), built=(len(d), len(p)))
        del d, p
    out['count_exact'] = all(tuple(v['counted']) == tuple(v['built']) for v in out['count_check'].values())
    print(json.dumps(out), flush=True)
    n, E, b, adj, rec, why = source(9)
    d9, l9 = count_ak6(rec, adj)
    out.update(vertices=n, edges=len(E), clauses=len(b), recognize=why, ak6_defs=d9, ak6_lines=l9, ak6_over_v13_def_limit=d9 > 2000000)
    print(json.dumps(out), flush=True)
    if 'merged' in stages:
        t = time.process_time()
        defs, proof = U10.certificate(rec, adj, max(abs(l) for c in b for l in c))
        out.update(merged_defs=len(defs), merged_lines=len(proof), merged_build_cpu=round(time.process_time() - t, 2))
        print(json.dumps(out), flush=True)
        out.update(hinted(b, defs, proof))
        del defs, proof
        (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
        print(json.dumps(out, default=str), flush=True)
    if 'ak6' in stages and d9 <= 2000000:
        if (OUT / 'run.json').exists():
            out = dict(json.loads((OUT / 'run.json').read_text()), **{k: v for k, v in out.items() if k not in ('ak6_m9',)})
        AK6.ADJ = adj
        t = time.process_time()
        defs, proof = AK6.certificate(rec, max(abs(l) for c in b for l in c))
        r = dict(defs=len(defs), lines=len(proof), build_cpu=round(time.process_time() - t, 2))
        r.update(hinted(b, defs, proof))
        out['ak6_m9'] = r
        (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
        print(json.dumps(out, default=str), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:] or ['merged'])
