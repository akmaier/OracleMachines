"""X81: polarity-aware canonical hole order with full backtracking (growing-family bound, after X77).

X77: colour refinement on the clause-variable graph ignores polarity and
branches only at the first individualization, so after X75's transforms
sinz/order keeps 3 classes, bubble/adder n/2 + 1 and w76_mixed 10-25.
Here each hole is labelled on its clause-literal graph:
  nodes     every clause; two literal nodes per variable (v, not v) joined
            by a complement link
  colours   a pigeon variable's occupying literal (the hole's lit) and its
            complement start as 'occ' / 'nocc'; both literals of an
            auxiliary variable start as 'aux'; clauses start by length.
            Flipping a variable's sign swaps its two literal nodes, so the
            colouring is invariant under renaming and sign flips
  refine    clause colour = (old, sorted colours of its literal nodes);
            literal colour = (old, sorted clause colours, complement's
            colour); colours are re-ranked by sorted signatures, so colour
            ids are comparable across holes and branches
  search    individualize-and-refine with backtracking at every level:
            the target cell is the smallest non-singleton literal cell
            (least colour); every member is tried; children whose refined
            colour trace is not least are pruned (an invariant prune); at a
            discrete leaf the hole is emitted (clauses by colour, literals by
            colour, pigeon lits by first occurrence) and the least
            canon_signed form over all leaves wins. A leaf budget (LEAVES)
            bounds the search; when it is hit the result is the least leaf
            seen so far (counted; soundness is unaffected, v4 checks)
Then X66's construct runs unchanged on the reordered holes, as in X77.
Inputs: X75's 11 bases and their 110 transforms (same seeds).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x81_polarity_canon W94DIR
Written by Opus (Claude Opus 5.5) for todo.md task X81.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_w6_cold_union as W6
import experiments.claude_x60_shape_classes as X60
import experiments.claude_x66_classes_tree_trim as X66
import experiments.claude_x75_class_invariance as X75

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x81-polarity-canon')
LEAVES = 256
AUTS = True   # v2 (after bubble/adder hit the leaf budget on 80 holes at 34-37 s): equal leaves give a checked automorphism; children in the orbit of an explored child under automorphisms fixing the path are skipped


def rank(sig):
    keys = sorted(set(sig.values()))
    r = {k: i for i, k in enumerate(keys)}
    return {x: r[s] for x, s in sig.items()}, len(keys)


class Found(Exception):
    pass


def order_hole(lits, local, stats, known=None):
    pig = {abs(l): l for l in lits}
    vs = sorted({abs(l) for c in local for l in c} | set(pig))
    nodes = [x for v in vs for x in (v, -v)]
    occ = defaultdict(list)
    for i, c in enumerate(local):
        for l in c:
            occ[l].append(i)

    def refine(lcol):
        ccol, nc = rank({i: (len(c),) for i, c in enumerate(local)})
        nl = len(set(lcol.values()))
        for _ in range(200):
            ccol2, nc2 = rank({i: (ccol[i], tuple(sorted(lcol[l] for l in c))) for i, c in enumerate(local)})
            lcol2, nl2 = rank({x: (lcol[x], tuple(sorted(ccol2[i] for i in occ[x])), lcol[-x]) for x in nodes})
            stable = nc2 == nc and nl2 == nl
            lcol, ccol, nl, nc = lcol2, ccol2, nl2, nc2
            if stable:
                break
        return lcol, ccol, nl

    def emit(lcol, ccol):
        idx = sorted(range(len(local)), key=lambda i: (ccol[i], tuple(sorted(lcol[l] for l in local[i])), i))
        nl = [sorted(local[i], key=lambda l: lcol[l]) for i in idx]
        order, seen = [], set()
        for c in nl:
            for l in c:
                if abs(l) in pig and abs(l) not in seen:
                    seen.add(abs(l))
                    order.append(pig[abs(l)])
        order += sorted((l for l in lits if abs(l) not in seen), key=lambda l: lcol[l])
        return order, nl

    def trace(lcol, ccol, n):
        cells = Counter(lcol.values())
        return (n, tuple(sorted(cells.items())), tuple(sorted(Counter(ccol.values()).items())))

    init = {x: (0 if abs(x) in pig and x == pig[abs(x)] else 1 if abs(x) in pig else 2,) for x in nodes}
    best = [None]
    leaves = [0]
    hit = [False]
    auts = []
    cset = {frozenset(c) for c in local}

    def automorphism(a, b):
        inv = {c: x for x, c in b.items()}
        pi = {x: inv[a[x]] for x in nodes}
        if all(pi[-x] == -pi[x] for x in nodes) and all(frozenset(pi[l] for l in c) in cset for c in local):
            return pi
        return None

    def search(lcol, ccol, n, path=()):
        if leaves[0] >= LEAVES:
            hit[0] = True
            return
        if n == len(nodes):
            leaves[0] += 1
            o, nl = emit(lcol, ccol)
            key = repr(V4.canon_signed(o, nl))
            if best[0] is not None and key == best[0][0] and AUTS:
                pi = automorphism(best[0][3], lcol)
                if pi:
                    auts.append(pi)
                    stats['automorphisms'] += 1
            if best[0] is None or key < best[0][0]:
                best[0] = (key, o, nl, lcol)
            if known is not None and key in known:      # v3: a leaf equal to an earlier hole's canonical form proves isomorphism, so it is this hole's least form
                best[0] = (key, o, nl, lcol)
                raise Found
            return
        cells = defaultdict(list)
        for x in nodes:
            cells[lcol[x]].append(x)
        c0 = min((len(m), k) for k, m in cells.items() if len(m) > 1)[1]
        kids, reps = [], []                                # orbit members share the trace, so only representatives are refined
        for pick in cells[c0]:
            fix = [pi for pi in auts if all(pi[x] == x for x in path)]
            if fix and orbit(pick, reps, fix):
                stats['pruned'] += 1
                continue
            reps.append(pick)
            r = refine({x: (lcol[x], 1 if x == pick else 0) for x in nodes})
            kids.append((pick, trace(*r), r))
        t0 = min(t for _, t, _ in kids)
        done = []
        for pick, t, r in kids:
            if t != t0:
                continue
            fix = [pi for pi in auts if all(pi[x] == x for x in path)]
            if fix and orbit(pick, done, fix):
                stats['pruned'] += 1
                continue
            done.append(pick)
            search(*r, path=path + (pick,))

    def orbit(y, done, fix):
        seen, todo = {y}, [y]
        while todo:
            x = todo.pop()
            for pi in fix:
                z = pi[x]
                if z in done:
                    return True
                if z not in seen:
                    seen.add(z)
                    todo.append(z)
        return False
    try:
        search(*refine(rank(init)[0]))
    except Found:
        stats['known_hits'] += 1
    if known is not None:
        known.add(best[0][0])
    stats['leaves_max'] = max(stats['leaves_max'], leaves[0])
    stats['budget_hit'] += hit[0]
    return best[0][1], best[0][2]


def construct(cnf):
    base = X60.holes_of
    stats = Counter()
    known = set()

    def holes_of(c):
        fam, holes = base(c)
        out = []
        for h in holes:
            lits, local = order_hole(h['lits'], h['local'], stats, known)
            out.append(dict(lits=lits, local=local))
        return fam, out
    X60.holes_of = holes_of
    try:
        cert, info = X66.construct(cnf)
    finally:
        X60.holes_of = base
    return cert, dict(info, **stats)


def main(w94dir, only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    x77 = {(r['base'], r['seed']): r for r in json.load(open('experiments/results/x77-invariant-canon/run.json'))['rows']}
    rows = []
    for name, cnf in X75.bases(w94dir):
        if only and only not in name:
            continue
        _, info0 = construct(cnf)
        for i in range(X75.T):
            t = X75.transform(cnf, 75075 + i)
            t0 = time.process_time()
            cert, info = construct(t)
            row = dict(base=name, seed=75075 + i, base_classes=info0.get('classes'), classes=info.get('classes'),
                       lines=info.get('proof_lines'), build_cpu=round(time.process_time() - t0, 2), stage=info.get('stage'),
                       leaves_max=info.get('leaves_max'), budget_hit=info.get('budget_hit'),
                       x77_classes=x77[(name, 75075 + i)]['classes'], x77_lines=x77[(name, 75075 + i)]['lines'],
                       x77_build_cpu=x77[(name, 75075 + i)]['build_cpu'])
            if cert is None:
                row['result'] = 'declined'
            else:
                text = W6.dimacs([list(c) for c in t]).encode()
                (d / 'r.cnf').write_bytes(text)
                p = d / 'r.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
                ok, why = V4.verify(p)
                row.update(result='verified' if ok else 'rejected', reason=why)
            rows.append(row)
        g = [r for r in rows if r['base'] == name]
        print(json.dumps(dict(base=name, base_classes=g[0]['base_classes'], classes=dict(Counter(r['classes'] for r in g)),
                              x77=dict(Counter(r['x77_classes'] for r in g)), results=dict(Counter(r['result'] for r in g)),
                              lines=(min(r['lines'] or 0 for r in g), max(r['lines'] or 0 for r in g)),
                              cpu=(min(r['build_cpu'] for r in g), max(r['build_cpu'] for r in g)),
                              leaves=max(r['leaves_max'] or 0 for r in g), budget_hit=sum(r['budget_hit'] or 0 for r in g))), flush=True)
    if only:
        return
    s = dict(n=len(rows), by_result=dict(Counter(r['result'] for r in rows)), rejected=sum(r['result'] == 'rejected' for r in rows),
             classes_equal_base=sum(r['classes'] == r['base_classes'] for r in rows),
             x77_classes_equal_base=sum(r['x77_classes'] == r['base_classes'] for r in rows),
             budget_hit_holes=sum(r['budget_hit'] or 0 for r in rows),
             lines_ratio_vs_x77_median=sorted((r['lines'] or 1) / (r['x77_lines'] or 1) for r in rows)[len(rows) // 2],
             build_cpu_median=sorted(r['build_cpu'] for r in rows)[len(rows) // 2], build_cpu_max=max(r['build_cpu'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:3])
