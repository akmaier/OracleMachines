"""AL8 / AL9: a clique-pigeonhole route for colouring formulas, and its complement audit.

Route (from blinded clauses; no variable numbers, signs or clause order): AK6's colouring-structure recovery (vertex
colour literals, colour names, edges) -> an exact maximum clique of the recovered graph (networkx.max_weight_clique,
unit weights). If the clique has more than k vertices, take k + 1 of them and emit a verifier-v4 capacity_hall
certificate: pigeons = their at-least-one clauses (source clauses, disjoint variables); one hole per colour a with the
clique vertices' colour-a literals, capacity 1, justified by 'subsets' (every pair's edge conflict clause is in the
source); k holes < k + 1 pigeons. Checked in-process by verify_certificate_v4.check_capacity on the normalized source.
Otherwise (or if the structure is not recovered) the route declines. It never answers SAT.
AL8 sources: AK4's 8 blinded queens sources. Prediction: fires on Q5 / 4 and Q7 / 6 (a row is a (k + 1)-clique) in
under 1 s; declines on Q6 / 6 and Q8 / 8 (largest clique = k), and on every chi-colour (SAT) source.
AL9 audit: also AH4's 8 Mycielski sources (triangle-free: omega = 2) and AK11's 20 random-graph colourings; the route
must fire exactly where omega > k (omega computed on the canonical graph, independently of the route), with no wrong
answer.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al8_clique_route
Written by Opus (Claude Opus 5.5) for todo.md tasks AL8 / AL9.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1           # noqa: E402
import verify_certificate_v4 as V4        # noqa: E402

OUT = Path('experiments/results/al8-clique-route')


def route(cnf):
    import networkx as nx
    import experiments.claude_ak6_mycielski_route as AK6
    st, why = AK6.colouring_structure([tuple(c) for c in cnf])
    if st is None:
        return 'declined', why, None
    lits, adj, k = st
    G = nx.Graph()
    G.add_nodes_from(range(len(lits)))
    G.add_edges_from((u, v) for u in adj for v in adj[u] if u < v)
    clique, _ = nx.max_weight_clique(G, weight=None)
    if len(clique) <= k:
        return 'declined', f'largest clique {len(clique)} <= {k} colours', len(clique)
    C = sorted(clique)[:k + 1]
    pigeons = [list(lits[v]) for v in C]
    holes = [dict(lits=[lits[v][a] for v in C], c=1, subsets=True) for a in range(k)]
    norm = V1.normalize([list(c) for c in cnf])
    ok, why = V4.check_capacity(norm, set(norm), pigeons, holes)
    return ('UNSAT' if ok else 'UNSAT_unchecked'), why, len(clique)


def omega_canonical(n, E):
    import networkx as nx
    G = nx.Graph()
    G.add_nodes_from(range(n))
    G.add_edges_from(E)
    return len(nx.max_weight_clique(G, weight=None)[0])


def sources():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_ak4_queens_colouring as AK4
    out = []
    for fam, mod, tag, res in (('AK4', AK4, 'ak4', 'ak4-queens-colouring'), ('AH4', AH4, 'ah4', 'ah4-mycielski')):
        man = {m['canonical_sha256']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for meta, cnf in mod.instances():
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            b = AC17.blind(cnf, f'{tag}:blind:{ch}')
            m = man[ch]
            if fam == 'AK4':
                n, E = AK4.queens(meta['n'])
            else:
                n, E = AH4.mycielski(int(meta['graph'][1:]))
            out.append(dict(family=fam, name=f"{meta['graph']}/{meta['colours']}", truth=meta['truth'], k=meta['colours'],
                            omega=omega_canonical(n, E), manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == m['sha256'], cnf=b))
    import experiments.claude_ak11_route_audit as AK11
    import random
    for s in AK11.sources():
        if s['kind'] != 'random':
            continue
        i = int(s['name'].split('_')[0][1:])
        n = 10 + i
        rng = random.Random(f'ak11:graph:{i}')
        E = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < 0.45]
        import verify_model as VM
        out.append(dict(family='AK11', name=f"{s['name']}/{s['colours']}", truth=s['truth'], k=s['colours'], omega=omega_canonical(n, E),
                        manifest_match=None, cnf=[tuple(c) for c in VM.read_dimacs(s['raw'])]))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in sources():
        t = time.process_time()
        res, why, om = route(s['cnf'])
        cpu = time.process_time() - t
        r = dict(family=s['family'], name=s['name'], truth=s['truth'], k=s['k'], omega=s['omega'], manifest_match=s['manifest_match'],
                 route=res, reason=why, recovered_omega=om, cpu=round(cpu, 3),
                 expected_fire=s['omega'] > s['k'], fired=res == 'UNSAT')
        r['as_predicted'] = r['fired'] == r['expected_fire']
        r['wrong'] = res == 'UNSAT' and s['truth'] is True
        rows.append(r)
        print(json.dumps(r), flush=True)
    s = dict(load=os.getloadavg(), sources=len(rows), fired=sum(r['fired'] for r in rows), as_predicted=sum(r['as_predicted'] for r in rows),
             wrong=sum(r['wrong'] for r in rows), unchecked=sum(r['route'] == 'UNSAT_unchecked' for r in rows),
             by_family={f: dict(n=sum(r['family'] == f for r in rows), fired=sum(r['fired'] for r in rows if r['family'] == f),
                                expected=sum(r['expected_fire'] for r in rows if r['family'] == f)) for f in ('AK4', 'AH4', 'AK11')},
             max_cpu=max(r['cpu'] for r in rows))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
