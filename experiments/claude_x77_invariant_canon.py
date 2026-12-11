"""X77: a shuffle-invariant hole order before canonicalization (growing-family bound, after X75).

X75: holes that are copies of one encoding split into singleton classes when
the clause order differs, because the construct orders each hole's clauses
(and so its literals and auxiliary numbering) by source order. Here each
hole is first put into a canonical order by colour refinement on its
clause-variable incidence graph:
  colours   variables start as 'pigeon' (occupying literal) or 'aux';
            clauses start by length; each round, a clause's colour is the
            sorted multiset of its variables' colours, a variable's colour
            is its old colour plus the sorted multiset of its clauses'
            colours (polarity ignored, so sign renamings do not matter);
            colours are re-ranked by sorting the signatures, so equal holes
            get equal colour maps; stop when the number of colours is stable
  order     clauses by (colour, sorted variable colours); literals within a
            clause by variable colour; ties keep source order
  lits      pigeon literals by first occurrence in that clause order
  v2 (after a first check: refinement alone left 3 / 16 / 10 classes on
            transformed sinz/order, totalizer/commander, bubble/adder): while
            some variable colour class has more than one member, give the
            first member of the smallest such class (by first clause, then
            index) its own colour and refine again. Tied variables in equal
            holes are usually automorphic, so the choice should not matter;
            where it does, classes can still split (measured)
  v3 (refinement ignores polarity, so e.g. a Sinz chain's two directions
            stay tied and v2 left 3 / 9 classes on sinz/order, bubble/adder):
            at the first individualization, branch over every member of the
            smallest tied cell and keep the order whose canon_signed form is
            least; later levels stay greedy
Then X66's construct runs unchanged on the reordered holes (classes by v4
canon_signed, counter choice, trimming; v4 checks the certificate, so the
verifier is untouched). Ties left by refinement (automorphic positions) are
broken by source order, which can still split classes; this is measured.
Inputs: X75's 11 bases and their 110 transforms (same seeds).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x77_invariant_canon W94DIR
Written by Opus (Claude Opus 5.5) for todo.md task X77.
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

OUT = Path('experiments/results/x77-invariant-canon')
INDIVIDUALIZE = True
BRANCH = True


def order_hole(lits, local):
    pig = {abs(l) for l in lits}
    vs = sorted({abs(l) for c in local for l in c} | pig)
    occ = defaultdict(list)
    for i, c in enumerate(local):
        for l in c:
            occ[abs(l)].append(i)

    def rank(sig):
        keys = sorted(set(sig.values()))
        r = {k: i for i, k in enumerate(keys)}
        return {x: r[s] for x, s in sig.items()}, len(keys)
    def refine(vcol):
        ccol, nc = rank({i: (len(c),) for i, c in enumerate(local)})
        nv = len(set(vcol.values()))
        for _ in range(50):
            ccol2, nc2 = rank({i: (ccol[i], tuple(sorted(vcol[abs(l)] for l in c))) for i, c in enumerate(local)})
            vcol2, nv2 = rank({v: (vcol[v], tuple(sorted(ccol2[i] for i in occ[v]))) for v in vs})
            stable = nc2 == nc and nv2 == nv
            vcol, ccol, nv, nc = vcol2, ccol2, nv2, nc2
            if stable:
                break
        return vcol, ccol, nv
    def cells_of(vcol):
        cells = defaultdict(list)
        for v in vs:
            cells[vcol[v]].append(v)
        return cells

    def finish(vcol, ccol, nv):
        while nv < len(vs) and INDIVIDUALIZE:              # v2: individualize-and-refine until every variable is distinct
            cells = cells_of(vcol)
            c0 = min((len(m), k) for k, m in cells.items() if len(m) > 1)[1]
            pick = min(cells[c0], key=lambda v: (min(occ[v]) if occ[v] else 0, v))
            vcol, ccol, nv = refine({v: (vcol[v], 1 if v == pick else 0) for v in vs})
        return vcol, ccol, nv

    def emit(vcol, ccol):
        idx = sorted(range(len(local)), key=lambda i: (ccol[i], tuple(sorted(vcol[abs(l)] for l in local[i])), i))
        nl = [sorted(local[i], key=lambda l: vcol[abs(l)]) for i in idx]
        pos = {abs(l): l for l in lits}
        order, seen = [], set()
        for c in nl:
            for l in c:
                if abs(l) in pos and abs(l) not in seen:
                    seen.add(abs(l))
                    order.append(pos[abs(l)])
        order += sorted((l for l in lits if abs(l) not in seen), key=lambda l: vcol[abs(l)])
        return order, nl
    import verify_certificate_v4 as V4
    vcol, ccol, nv = refine(rank({v: (0 if v in pig else 1,) for v in vs})[0])
    if nv < len(vs) and INDIVIDUALIZE and BRANCH:          # v3: branch over the smallest tied cell once, keep the least canon_signed
        cells = cells_of(vcol)
        c0 = min((len(m), k) for k, m in cells.items() if len(m) > 1)[1]
        best = None
        for pick in cells[c0]:
            r = finish(*refine({v: (vcol[v], 1 if v == pick else 0) for v in vs}))
            o, nl = emit(r[0], r[1])
            key = repr(V4.canon_signed(o, nl))
            if best is None or key < best[0]:
                best = (key, o, nl, r[2])
        return best[1], best[2], best[3]
    vcol, ccol, nv = finish(vcol, ccol, nv)
    order, new_local = emit(vcol, ccol)
    return order, new_local, nv


def construct(cnf):
    base = X60.holes_of
    stats = Counter()

    def holes_of(c):
        fam, holes = base(c)
        out = []
        for h in holes:
            lits, local, nv = order_hole(h['lits'], h['local'])
            stats['colours_max'] = max(stats['colours_max'], nv)
            out.append(dict(lits=lits, local=local))
        return fam, out
    X60.holes_of = holes_of
    try:
        cert, info = X66.construct(cnf)
    finally:
        X60.holes_of = base
    return cert, dict(info, **stats)


def main(w94dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    for name, cnf in X75.bases(w94dir):
        _, info0 = construct(cnf)
        for i in range(X75.T):
            t = X75.transform(cnf, 75075 + i)
            t0 = time.process_time()
            cert, info = construct(t)
            row = dict(base=name, seed=75075 + i, base_classes=info0.get('classes'), classes=info.get('classes'),
                       lines=info.get('proof_lines'), build_cpu=round(time.process_time() - t0, 2), stage=info.get('stage'))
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
                              results=dict(Counter(r['result'] for r in g)),
                              lines=(min(r['lines'] or 0 for r in g), max(r['lines'] or 0 for r in g)))), flush=True)
    x75 = {(r['base'], r['seed']): r for r in json.load(open('experiments/results/x75-class-invariance/run.json'))['rows']}
    s = dict(n=len(rows), by_result=dict(Counter(r['result'] for r in rows)), rejected=sum(r['result'] == 'rejected' for r in rows),
             classes_equal_base=sum(r['classes'] == r['base_classes'] for r in rows),
             base_classes_vs_x75={b: (next(r['base_classes'] for r in rows if r['base'] == b), next(x['base_classes'] for k, x in x75.items() if k[0] == b))
                                  for b in dict.fromkeys(r['base'] for r in rows)},
             lines_ratio_vs_x75_median=sorted((r['lines'] or 1) / (x75[(r['base'], r['seed'])]['lines'] or 1) for r in rows)[len(rows) // 2])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
