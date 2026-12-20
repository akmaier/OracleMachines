"""W20-03: is 03281 (tseitin3_d4_renamed_80) a parity formula whose equations a v22 certificate could use?
Structure read from the clauses only: one-hot groups (a 3-clause of positive-or-negative literals with all three
pairwise exclusions as binary clauses), then the 4-clauses grouped by the set of one-hot groups they touch; per group of
4 one-hot groups ('vertex') the forbidden combinations of values (each 4-clause forbids one value tuple: its literals
are the negations of the chosen value literals). Tested: forbidden tuples per vertex = exactly the tuples t with sum_i s_i t_i != r (mod 3) for one sign vector
s in {+1, -1}^4 and one r (an oriented mod-3 Tseitin constraint), or the same mod 2 (parity); per edge, whether its two
vertices see it with opposite signs (orientation). Also whether XOR groups
exist (V20-11: none). Reported: groups, vertices, per-vertex modulus / right-hand side, and, since each vertex's (signs, r) is defined up to a
global flip, flips chosen so that every edge has opposite signs at its two vertices (consistent or not); then the total
charge sum f_v r_v (mod 3) -- summing the oriented equations cancels every edge, so a nonzero total is 0 = charge.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_03_tseitin3_structure W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task W20-03.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/w20-03-tseitin3-structure')


def main(w6):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(sorted(set(c))) for c in VM.read_dimacs((Path(w6) / 'src' / '03281.cnf').read_bytes())]
    S = set(cnf)
    groups = []
    for c in cnf:
        if len(c) == 3 and all(tuple(sorted((-a, -b))) in S for a, b in combinations(c, 2)):
            groups.append(c)
    gof = {l: gi for gi, g in enumerate(groups) for l in g}           # literal 'value j of group gi' -> gi
    val = {l: j for g in groups for j, l in enumerate(g)}
    quad = [c for c in cnf if len(c) == 4]
    vert = defaultdict(list)
    bad = 0
    for c in quad:
        if not all(-l in gof for l in c):
            bad += 1
            continue
        key = tuple(sorted(gof[-l] for l in c))
        vert[key].append(tuple(val[-l] for l in sorted(c, key=lambda l: gof[-l])))
    out = dict(clauses=len(cnf), onehot_groups=len(groups), quad=len(quad), quad_not_on_groups=bad, vertices=len(vert),
               quads_per_vertex=dict(Counter(len(v) for v in vert.values())))
    kinds, rhs, orient = Counter(), [], {}
    deg = Counter(g for k in vert for g in k)
    for k, tuples in vert.items():
        fb = set(tuples)
        allt = set(product(range(3), repeat=len(k)))
        hit = None
        for mod in (3, 2):
            for sg in product((1, -1), repeat=len(k)):
                for r in range(mod):
                    if fb == {t for t in allt if sum(a * b for a, b in zip(sg, t)) % mod != r}:
                        hit = (mod, r, sg)
                        break
                if hit:
                    break
            if hit:
                break
        kinds[str(hit[0]) if hit else 'other'] += 1
        if hit:
            rhs.append(hit)
            for g, sgn in zip(k, hit[2]):
                orient.setdefault(g, []).append(sgn)
    # each vertex's (signs, r) is defined up to a global flip; choose flips f_v so that every edge has opposite signs
    edge_ends = defaultdict(list)
    flips, ok_orient = {}, None
    if all(m == 3 for m, _, _ in rhs) and len(rhs) == len(vert):
        vinfo = dict(zip(vert.keys(), rhs))
        for k, (m, r, sg) in vinfo.items():
            for g, sgn in zip(k, sg):
                edge_ends[g].append((k, sgn))
        ok_orient = True
        for start in vinfo:
            if start in flips:
                continue
            flips[start] = 1
            stack = [start]
            while stack:
                u = stack.pop()
                for g, sgn in zip(u, vinfo[u][2]):
                    for w, sw in edge_ends[g]:
                        if w == u:
                            continue
                        need = -flips[u] * sgn * sw            # f_w * sw must equal -(f_u * sgn)
                        if w not in flips:
                            flips[w] = need
                            stack.append(w)
                        elif flips[w] != need:
                            ok_orient = False
        charge = sum(flips[k] * vinfo[k][1] for k in vinfo) % 3 if ok_orient else None
        out.update(orientation_consistent=ok_orient, total_charge_mod3=charge)
    out.update(vertex_kinds=dict(kinds), group_degree=dict(Counter(deg.values())),
               rhs_sum_mod3=sum(r for m, r, _ in rhs if m == 3) % 3 if rhs and all(m == 3 for m, _, _ in rhs) else None,
               edges_opposite_signs=sum(1 for v in orient.values() if len(v) == 2 and v[0] == -v[1]), edges_seen=len(orient))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
