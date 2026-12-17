"""AP1: the apex is the only vertex passing AK6's peel test in every Mycielskian M_i, i >= 4 -- a degree argument (see the
doc), checked exhaustively for M4 .. M10: per level, the vertices of degree (|V| - 1) / 2, the vertices passing the full
peel test (AO1.candidates), the maximum degree of copies and shadows against the argument's bounds.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap1_apex_unique
Written by Opus (Claude Opus 5.5) for todo.md task AP1.
"""
import json
import os
from pathlib import Path

OUT = Path('experiments/results/ap1-apex-unique')


def main():
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_ao1_mycielski_complete as AO1
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(4, 11):
        n, E = AH4.mycielski(i)
        adj = {v: set() for v in range(n)}
        for a, b in E:
            adj[a].add(b)
            adj[b].add(a)
        V, levels = set(range(n)), []
        while len(V) > 2:
            m = (len(V) - 1) // 2
            deg = {v: len(adj[v] & V) for v in V}
            size_ok = [v for v in V if deg[v] == m]
            full = AO1.candidates(V, adj) if len(V) > 5 else None
            p = AK6.peel(V, adj)
            z, C, sh = p
            copy_max = max(deg[c] for c in C)
            shadow_max = max(deg[u] for u in sh.values())
            levels.append(dict(vertices=len(V), half=m, degree_half=len(size_ok), peel_candidates=None if full is None else len(full),
                               apex_degree=deg[z], copy_max=copy_max, shadow_max=shadow_max))
            V = C
        r = dict(graph=f'M{i}', vertices=n, levels=levels,
                 unique_above_base=all(l['degree_half'] == 1 for l in levels if l['vertices'] > 5),
                 bounds_hold=all(l['copy_max'] < l['half'] and l['shadow_max'] < l['half'] for l in levels if l['vertices'] > 5))
        rows.append(r)
        print(r['graph'], r['vertices'], r['unique_above_base'], r['bounds_hold'], [(l['vertices'], l['degree_half'], l['peel_candidates'], l['copy_max'], l['shadow_max']) for l in levels], flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
