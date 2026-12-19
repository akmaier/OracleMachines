"""U19-15: what does V89 learn on AS9's n = 11, k = 1 UNSAT member (01a1c56c61c8b698) that the Latin route lacks?
Decoding (as T19-10): AS2.decode's groups, T19-10's three families; the cell family is the one whose groups are the
blocks' row sides in two of the three family pairs (each literal's cell group is the one it shares with no other cell
group). Simpler and equivalent here: a literal's cell is identified by its group in the family F such that every
inequality clue clause joins literals of two different F-groups that share no other group -- the clue clauses are the
binary nogoods (-a v -b) whose literals share no group; their two literals' cell groups give a cell-graph edge.
Per learned lemma of V89's proof: the literals' cell groups (variables outside the group literals are counted apart),
the largest connected set of those cells in the inequality graph ('span'), the number of distinct cells, and whether
the lemma is a pure Latin fact (all its cells in one row or column, no clue edge among them).
Reported: distribution of spans, cells and lemma widths, by proof position quartile.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_15_proof_spans AS9_SRC
Written by Opus (Claude Opus 5.5) for todo.md task U19-15.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-15-proof-spans')


def main(src):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_t19_10_hall as H
    import experiments.claude_v89_fast_cdcl as V89
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = [tuple(c) for c in VM.read_dimacs((Path(src) / '01a1c56c61c8b698.cnf').read_bytes())]
    (k, groups, owner), _ = AS2.decode(cnf)
    gs = lambda l: set(owner[l])
    clue = [(-c[0], -c[1]) for c in cnf if len(c) == 2 and -c[0] in owner and -c[1] in owner and not (gs(-c[0]) & gs(-c[1]))]
    # the cell family: for clue literals a, b the two cell groups are the ones whose pair differs from the value groups;
    # identify families with T19-10's relation and pick the one in which clue endpoints' groups are always distinct and
    # which makes clue edges join groups that intersect a common row/column group (adjacent cells)
    nb = defaultdict(set)
    for l, g3 in owner.items():
        for a in g3:
            for b in g3:
                if a != b:
                    nb[a].add(b)
    fam_of = {}
    fams = []
    for g in range(len(groups)):
        if g in fam_of:
            continue
        f = [h for h in range(len(groups)) if h == g or (h not in nb[g] and len(nb[g] & nb[h]) != 1)]
        for h in f:
            fam_of[h] = len(fams)
        fams.append(f)
    assert len(fams) == 3 and all(len(f) == k * k for f in fams), [len(f) for f in fams]
    # a clue (a, b) relates two cells with values v_a <= v_b style: a and b share no group; the cell family is the one
    # in which, over all clues, the endpoints' groups take the fewest distinct pairs (each clue pair of cells repeats
    # for many value pairs)
    best = None
    for fi in range(3):
        cg = lambda l, fi=fi: next(g for g in owner[l] if fam_of[g] == fi)
        pairs = {frozenset((cg(a), cg(b))) for a, b in clue}
        if best is None or len(pairs) < best[1]:
            best = (fi, len(pairs))
    cf = best[0]
    cell = {l: next(g for g in owner[l] if fam_of[g] == cf) for l in owner}
    adj = defaultdict(set)
    for a, b in clue:
        adj[cell[a]].add(cell[b])
        adj[cell[b]].add(cell[a])
    t = time.process_time()
    st, pr = V89.cdcl([list(c) for c in cnf], Counter())
    assert st == 'UNSAT'
    cpu = round(time.process_time() - t, 2)
    # row / column lines of cells: the other two families' groups meet a cell group in one literal each; cells sharing
    # a group of family r share a line
    line = defaultdict(set)
    for l, c in cell.items():
        for g in owner[l]:
            if g != c:
                line[c].add(g)
    rows = []
    for i, lem in enumerate(pr):
        cells = {cell[x] for l in lem for x in (l, -l) if x in cell}
        aux = sum(1 for l in lem if l not in cell and -l not in cell)
        best_comp = 0
        seen = set()
        for c in cells:
            if c in seen:
                continue
            comp, stck = set(), [c]
            while stck:
                u = stck.pop()
                if u in comp:
                    continue
                comp.add(u)
                stck += [w for w in adj[u] if w in cells and w not in comp]
            seen |= comp
            best_comp = max(best_comp, len(comp))
        rows.append(dict(i=i, width=len(lem), cells=len(cells), span=best_comp, aux=aux,
                         clue_edges=sum(1 for c in cells for w in adj[c] if w in cells) // 2))
    q = len(rows) // 4 or 1
    dist = lambda key, rs: dict(sorted(Counter(r[key] for r in rs).items()))
    s = dict(source='01a1c56c61c8b698', clauses=len(cnf), clue_clauses=len(clue), cell_graph_edges=sum(len(v) for v in adj.values()) // 2,
             v89_cpu=cpu, lemmas=len(rows), span=dist('span', rows), cells=dist('cells', rows), width=dist('width', rows),
             span_ge3=sum(r['span'] >= 3 for r in rows), no_clue_edge=sum(r['clue_edges'] == 0 for r in rows),
             by_quartile=[dict(span_mean=round(sum(r['span'] for r in rows[j * q:(j + 1) * q]) / max(1, len(rows[j * q:(j + 1) * q])), 2),
                               cells_mean=round(sum(r['cells'] for r in rows[j * q:(j + 1) * q]) / max(1, len(rows[j * q:(j + 1) * q])), 2))
                          for j in range(4)])
    (OUT / 'run.json').write_text(json.dumps(dict(s, lemmas_detail=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
