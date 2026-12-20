"""V20-23: Mycielski M9 at 6 colours (chi - 3) through its embedded M7 -- far cheaper than M9 at 8 colours (U19-11)?
Sources as T19-18 / U19-11 (AH4.mycielski(i), AH4.colouring(..., k), blinded with seed 't19-18:blind:' + canonical
hash). Recognition: AK6.recognize's own steps (colouring_structure, Mycielski peels down to K2) without its final
'k = depth - 1' check, which declines here; the peel chain of M_i is levels[0..i-3]. The embedded M_(k+1) is the vertex
set after the first i - k - 1 peels, and its levels are levels[i-k-1:]; k colours is chi(M_(k+1)) - 1 for it. Every
colouring clause of that subgraph (ALO / AMO per vertex, edge clauses) is a source clause, so V20-07's merged
certificate with hints by construction (certificate(b, rec', adj, top) with rec' = the sub-chain) refutes the whole
source. Checked by v13_hints.check_hinted on the full M9 source. Recorded: lines, defs, generation / hinted CPU, RSS,
against U19-11 / V20-07's M9 at 8 colours (907,796 lines, hinted 10.96 s) and M7 at 6 colours alone (52,906 lines).
Also M8 at 6 colours (embedded M7 after one peel) as a second point.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_23_m9_six
Written by Opus (Claude Opus 5.5) for todo.md task V20-23.
"""
import hashlib
import json
from pathlib import Path
import resource
import sys
import time

OUT = Path('experiments/results/v20-23-m9-six')


def recognize_any(b):
    import experiments.claude_ak6_mycielski_route as AK6
    st, why = AK6.colouring_structure(b)
    if st is None:
        return None, why
    lits, adj, k = st
    V, levels = set(range(len(lits))), []
    while len(V) > 2:
        p = AK6.peel(V, adj)
        if p is None:
            return None, f'no Mycielski peel at {len(V)} vertices'
        levels.append(p)
        V = p[1]
    if len(V) != 2 or not (adj[min(V)] & V):
        return None, 'base is not K2'
    depth = len(levels) + 2
    if k > depth - 1:
        return None, f'{k} colours >= chi = {depth}: not refutable this way'
    skip = depth - (k + 1)                              # peels down to the embedded M_(k+1)
    return dict(lits=lits, levels=levels[skip:], k=k, depth=depth, skipped=skip), adj


def main():
    sys.path.insert(0, 'verifier')
    import verify_certificate_v13_hints as V13H
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_v20_07_constructive_hints as V07
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for i, k in ((8, 6), (9, 6)):
        n, E = AH4.mycielski(i)
        cnf = AH4.colouring(n, E, k)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        b = [tuple(c) for c in AC17.blind(cnf, f't19-18:blind:{ch}')]
        t = time.process_time()
        rec, adj = recognize_any(b)
        rcpu = round(time.process_time() - t, 2)
        t = time.process_time()
        defs, hp = V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
        gen = round(time.process_time() - t, 2)
        t = time.process_time()
        hk = V13H.check_hinted(b, dict(defs=defs, proof=hp))
        out = dict(i=i, colours=k, vertices=n, edges=len(E), clauses=len(b), depth=rec['depth'], peels_skipped=rec['skipped'],
                   embedded=f"M{rec['depth'] - rec['skipped']}", recognize_cpu=rcpu, defs=len(defs), lines=len(hp), gen_cpu=gen,
                   hinted=hk, hinted_cpu=round(time.process_time() - t, 2),
                   max_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20))
        res[f'M{i}_{k}'] = out
        print(json.dumps(out, default=str), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1, default=str))


if __name__ == '__main__':
    main()
