"""AO1: completeness of AK6's Mycielski recognition. Part 1 (graph level, canonical numbering): at every peel level of
M_i (i = 3 .. 8), count every vertex z satisfying the peel's conditions (N(z) independent of size (|V| - 1) / 2, and a
perfect matching copy -> shadow with N(u) = N_C(c) + {z}, by AK6.peel's rule applied to that z) -- exactly one candidate
per level means the peel is deterministic up to twins whatever the presentation. Part 2 (blinded): 5 blindings per M_i
(AC17.blind, seed 'ao1:blind:i:k') of AH4.colouring(M_i, i - 1): AK6.recognize must succeed with i - 2 levels; certificates
checked by v13 for M3 - M6 (all 5) and M7 (first blinding); M8 recognition only (its certificate has 1,009,744 lines).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao1_mycielski_complete
Written by Opus (Claude Opus 5.5) for todo.md task AO1.
"""
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/ao1-mycielski-complete')


def candidates(V, adj):
    """all z passing AK6.peel's per-z test on vertex set V."""
    n = len(V)
    if n < 5 or (n - 1) % 2:
        return []
    m = (n - 1) // 2
    out = []
    for z in sorted(V):
        U = adj[z] & V
        if len(U) != m or any(adj[u] & U for u in U):
            continue
        C = V - U - {z}
        used, ok = set(), True
        for c in sorted(C):
            want = (adj[c] & C) | {z}
            cand = [u for u in U if u not in used and (adj[u] & V) == want]
            if not cand:
                ok = False
                break
            used.add(min(cand))
        if ok:
            out.append(z)
    return out


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak6_mycielski_route as AK6
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(3, 9):
        n, E = AH4.mycielski(i)
        adj = {v: set() for v in range(n)}
        for a, b in E:
            adj[a].add(b)
            adj[b].add(a)
        V, levels = set(range(n)), []
        while len(V) > 2:
            cz = candidates(V, adj)
            levels.append(len(cz))
            p = AK6.peel(V, adj)
            V = p[1]
        cnf = AH4.colouring(n, E, i - 1)
        blind = []
        for k in range(5):
            b = AC17.blind(cnf, f'ao1:blind:{i}:{k}')
            t = time.process_time()
            rec, why = AK6.recognize(b)
            rcpu = time.process_time() - t
            row = dict(blinding=k, recognized=rec is not None, levels=len(rec['levels']) if rec else None, reason=why, recognize_cpu=round(rcpu, 3))
            if rec is not None and (i <= 6 or (i == 7 and k == 0)):
                r = AK6.route(b)
                row.update(certificate=r[0], lines=r[1].get('lines') if isinstance(r[1], dict) else None)
            blind.append(row)
        r = dict(graph=f'M{i}', vertices=n, apex_candidates_per_level=levels, unique=all(c == 1 for c in levels), blindings=blind)
        rows.append(r)
        print(json.dumps(r), flush=True)
    s = dict(load=os.getloadavg(), rows=rows, all_unique=all(r['unique'] for r in rows),
             recognized=sum(b['recognized'] for r in rows for b in r['blindings']),
             certified=sum(b.get('certificate') == 'UNSAT' for r in rows for b in r['blindings']))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(s['all_unique'], s['recognized'], s['certified'])


if __name__ == '__main__':
    main()
