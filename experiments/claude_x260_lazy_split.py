"""X260: shape-first only where the canonical ordering applies, with the split computed lazily (v7k22e).
X259 (negative): v7k22d computed X125.artificial_split for every hole list in an X60.holes_of wrapper; that also ran
inside X214's 1 s family gate on large order / sinz / totalizer inputs, exhausted the gate and lost 27 stable points.
v7k22e = v7k22c (X255) with the gate condition evaluated lazily: the X60.holes_of wrapper only records, per returned
list, which list each hole's local clause list belongs to (a dict insert per hole, no invariants). The widened inv_key
(outside artificial_split, on a commander / bubble sized hole -- the size test comes first, so other encodings never
reach it) computes artificial_split for that hole's list once, on first need, caches the verdict per list, and returns
the hole-unique key only when the split holds; otherwise the real invariant (v7k22g's behaviour).
Everything else is X255's code (imported). Measured against v7k22g as X255 / X259: X246's 90 grid points, the panels'
180 wphp, all of W6.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x260_lazy_split pair WORK X246WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x260_lazy_split w6 W6DIR WORK
  python3 -m experiments.claude_x260_lazy_split one CNF TRUTH OUTDIR NAME   (v7k22e worker)
Written by Opus (Claude Opus 5.5) for todo.md task X260.
"""
import json
from pathlib import Path
import sys

import experiments.claude_x255_canon_shape_first as X255

OWNER = {}            # id(local) -> the hole list it came from
LISTS = []            # keeps the lists alive (ids are not reused)
VERDICT = {}          # id(hole list) -> artificial_split verdict


def record_holes():
    import experiments.claude_x60_shape_classes as X60
    base = X60.holes_of
    if getattr(base, 'x260', False):
        return

    def holes_of(cnf):
        fam, holes = base(cnf)
        if holes and id(holes) not in VERDICT and not any(h is holes for h in LISTS[-4:]):
            LISTS.append(holes)
            for h in holes:
                OWNER[id(h['local'])] = holes
        return fam, holes
    holes_of.x260 = True
    X60.holes_of = holes_of


def install():
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x191_tree_decline as X191
    import verify_certificate_v4 as V4
    base = X191.install

    def inst():
        base()
        X255.wrap()
        widened = P.inv_key
        if not getattr(widened, 'x260', False):
            def inv_key(lits, local, rounds=3):
                if X255.IN_SPLIT[0]:
                    return widened(lits, local, rounds)
                key = (len(lits), len(local))
                sized = X255.SEEN.get(key)                     # X255's size cache, shared
                if sized is None:
                    import experiments.claude_x213_family_pre as X213
                    sized = X255.SEEN[key] = any(X213.hole_size(e, k, len(lits)) == len(local) for e in X255.ENCS for k in range(2, 9))
                if sized:
                    holes = OWNER.get(id(local))
                    ok = False
                    if holes is not None:
                        if id(holes) not in VERDICT:
                            VERDICT[id(holes)] = bool(P.artificial_split(holes, V4))   # X255's wrapper: real invariants
                        ok = VERDICT[id(holes)]
                    if not ok:                                  # not on a split list: the real invariant
                        X255.IN_SPLIT[0] += 1
                        try:
                            return widened(lits, local, rounds)
                        finally:
                            X255.IN_SPLIT[0] -= 1
                return widened(lits, local, rounds)
            inv_key.x255 = True
            inv_key.x260 = True
            P.inv_key = inv_key
        record_holes()
    X191.install = inst


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    install()
    import experiments.claude_x248_gate_slice as X248
    X248.worker(cnf_path, truth, outdir, name)


def pair(work, x246work, *pairs):
    src = Path('experiments/claude_x249_shape_first.py').read_text()
    a = src.index('\ndef pair(')
    b = src.index('\ndef main(')
    code = src[a + 1:b]
    for o, n in (("'v7k22s'", "'v7k22e'"), ("'experiments.claude_x249_shape_first'", "'experiments.claude_x260_lazy_split'"),
                 ("Path('experiments/results/x249-shape-first')", "Path('experiments/results/x260-lazy-split')"),
                 ("'x248_pair_for_x249'", "'x248_pair_for_x260'")):
        assert o in code, o
        code = code.replace(o, n)
    g = {'Path': Path, 'json': json}
    exec(compile(code, 'x249_pair_for_x260', 'exec'), g)
    g['pair'](work, x246work, *pairs)


def main():
    if sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x260_lazy_split', 'v7k17': 'experiments.claude_x248_gate_slice'})
        W.OUT = Path('experiments/results/x260-lazy-split/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
