"""AA6: can an exact boundary relation be discovered without a supplied cut and gadget order?

Inputs: Y10's ten cut-finder misses, the joins Y10 declined with '3 parts' (X110 run: parts = 3); bytes from Y10's panel,
hashes checked against Y10's ledger. Per input, with no cut, order or generator supplied:
  discovery    Y10's cut: minimum vertex cut between the ends of a double BFS on the primal graph (1-3 variables);
               the components of the graph minus the cut
  separation   for a candidate split (A, B) of the components: verified iff no clause has a variable in A's components
               and one in B's components (all shared variables lie in the cut)
  groupings    X110's (A = the component of the first far variable, B = the rest) and the exact enumeration of every
               nontrivial bipartition of the components (3 for 3 components)
  projections  for each verified split, both boundary relations by exhaustive cut assignment: P_A = {sigma : A and sigma
               SAT}, P_B likewise (V89, <= 8 assignments each); composed verdict SAT iff P_A and P_B intersect
  decision     X7's closure on the original bytes for the first verified split (a glued model checked against every
               clause, or the per-sigma refutations combined and RUP-checked), counted as an original decision
  forged cut   the true cut minus its first variable, presented as a cut: separation must fail (a clause crossing it)
Counts reported separately: discovery success (cut found, every grouping verified), projections agreeing across
bipartitions on the composed verdict, original decisions, and whether Y10's v7b / CDCL arms had already decided them.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aa6_boundary_discovery Y10PANEL WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task AA6.
"""
from collections import Counter
from itertools import product
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/aa6-boundary-discovery')


def analyse(cnf, outdir, name):
    import networkx as nx
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x7_compose as X7
    t0 = time.process_time()
    G = nx.Graph()
    for c in cnf:
        ws = sorted({abs(l) for l in c})
        G.add_nodes_from(ws)
        G.add_edges_from((x, y) for i, x in enumerate(ws) for y in ws[i + 1:])
    far = lambda x: max(nx.single_source_shortest_path_length(G, x).items(), key=lambda kv: (kv[1], -kv[0]))[0]
    u = far(min(G.nodes))
    v = far(u)
    cut = nx.minimum_node_cut(G, u, v) if not G.has_edge(u, v) else None
    sep = sorted(cut) if cut and 1 <= len(cut) <= 3 else None
    if sep is None:
        return dict(discovered=False, cpu=round(time.process_time() - t0, 3))
    H = G.copy()
    H.remove_nodes_from(sep)
    comps = sorted((set(x) for x in nx.connected_components(H)), key=lambda c: min(c))
    disc_cpu = time.process_time() - t0

    def separated(Avars, Bvars):
        return not any({abs(l) for l in c} & Avars and {abs(l) for l in c} & Bvars for c in cnf)

    def split_clauses(Avars):
        A = [c for c in cnf if {abs(l) for l in c} <= Avars | set(sep)]
        Aset = set(A)
        return A, [c for c in cnf if c not in Aset]

    def proj(part):
        out = []
        for sig in product((0, 1), repeat=len(sep)):
            units = [(x if b else -x,) for x, b in zip(sep, sig)]
            st, _ = V89.cdcl([tuple(c) for c in part] + units, Counter())
            if st == 'SAT':
                out.append(sig)
        return out
    ia = next(i for i, c in enumerate(comps) if u in c)
    groupings = {'x110': [ia]}
    for i in range(len(comps)):
        groupings[f'bip{i}'] = [i]
    res = {}
    for g, idx in groupings.items():
        Av = set().union(*(comps[i] for i in idx))
        Bv = set().union(*(comps[i] for i in range(len(comps)) if i not in idx))
        ok = separated(Av, Bv)
        A, B = split_clauses(Av)
        pa, pb = proj(A), proj(B)
        res[g] = dict(separated=ok, P_A=len(pa), P_B=len(pb), composed_sat=bool(set(pa) & set(pb)))
    # forged cut: drop the first cut variable and treat the rest as the cut
    forged = sep[1:]
    Hf = G.copy()
    Hf.remove_nodes_from(forged)
    fcomps = [set(x) for x in nx.connected_components(Hf)]
    if len(fcomps) >= 2:
        fa = fcomps[0]
        fb = set().union(*fcomps[1:])
        forged_res = dict(components=len(fcomps), separated=separated(fa, fb))
    else:
        Av = comps[ia]                                   # the true split, but with the dropped variable outside the cut
        forged_res = dict(components=1, separated=not any({abs(l) for l in c} & (Av | {sep[0]}) and {abs(l) for l in c} - (Av | {sep[0]}) - set(forged)
                                                         for c in cnf), note='graph stays connected without the dropped variable')
    # one original decision by X7's closure on the X110 split
    A, B = split_clauses(comps[ia])
    solver = X7.Solver(Path(outdir))
    per = {sig: (solver.solve('A', A, sep, sig, None), solver.solve('B', B, sep, sig, None), lambda l: l) for sig in product((0, 1), repeat=len(sep))}
    verdict, ok, why, lines = X7.closure(cnf, sep, per, Path(outdir), name)
    return dict(discovered=True, cut=len(sep), components=len(comps), discovery_cpu=round(disc_cpu, 3), groupings=res, forged=forged_res,
                decision=verdict, decision_checked=ok, decision_reason=why, cpu=round(time.process_time() - t0, 3))


def main(panel, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    y10 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/y10-cross-encodings/run.jsonl')}
    misses = [json.loads(l) for l in open('experiments/results/x110-separator-grouping/run.jsonl') if json.loads(l)['kind'] == 'join' and json.loads(l)['grouped']['parts'] == 3]
    rows = []
    for m in misses:
        p = Path(panel) / 'src' / f"{m['id']}.cnf"
        raw = p.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == y10[m['id']]['sha256'], m['id']
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        r = dict(id=m['id'], truth=m['truth'], clauses=len(cnf), y10=y10[m['id']] and {a: y10[m['id']][a]['result'] for a in ('reuse', 'v7b', 'cdcl')},
                 **analyse(cnf, work, m['id']))
        r['decision_correct'] = (r.get('decision') == 'SAT') == bool(m['truth']) if r.get('decision') else None
        rows.append(r)
        print(json.dumps(r), flush=True)
    s = dict(inputs=len(rows), discovered=sum(r['discovered'] for r in rows),
             all_groupings_separated=sum(r['discovered'] and all(g['separated'] for g in r['groupings'].values()) for r in rows),
             verdicts_agree_across_bipartitions=sum(r['discovered'] and len({g['composed_sat'] for g in r['groupings'].values()}) == 1 for r in rows),
             forged_rejected=sum(r['discovered'] and not r['forged']['separated'] for r in rows),
             decisions_checked=sum(bool(r.get('decision_checked')) for r in rows), decisions_correct=sum(bool(r.get('decision_correct')) for r in rows),
             new_vs_v7b_and_cdcl=[r['id'] for r in rows if r.get('decision_checked') and r['y10']['v7b'] != 'certified' and r['y10']['cdcl'] != 'certified'],
             smallest=min(rows, key=lambda r: r['clauses'])['id'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
