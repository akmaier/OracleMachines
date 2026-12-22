"""X259: shape-first only where the canonical ordering applies (v7k22d).
X255: v7k22c (v7k22g with v7j's step-2b mixed-class test widened for commander / bubble sized holes, so the shape slice
runs first, with X87.order_hole + X122.walk) gains 3 stable renamed wphp points on X246's grid / the panels but loses
W6's unrenamed wphp_bubble_3_64 / 4_32: there X125.artificial_split is False, shape() applies no ordering, and the
unordered shape slice displaces construct, which certifies them.
v7k22d = v7k22c with one more condition: a hole gets the hole-unique key only when its hole list passes
artificial_split (computed once per hole list, with the real invariants). The hole list is taken where the chain
produces it: X60.holes_of is wrapped right after each X191.install (below X210's tracker, which calls through it); the
wrapper records, per returned list, whether artificial_split(holes) holds, and the ids of its holes' local clause lists.
Everything else is X255's code (imported): the outermost inv_key re-placed after every X191.install, artificial_split
exempt via the shared flag.
Measured against v7k22g as X255: X246's 90 grid points and the panels' 180 wphp (one run, two more for changed verdicts),
all of W6 (X238's harness).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x259_split_gated pair WORK X246WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x259_split_gated w6 W6DIR WORK
  python3 -m experiments.claude_x259_split_gated one CNF TRUTH OUTDIR NAME   (v7k22d worker)
Written by Opus (Claude Opus 5.5) for todo.md task X259.
"""
import json
from pathlib import Path
import sys

import experiments.claude_x255_canon_shape_first as X255

SPLIT_LOCALS = set()          # id(local) of holes whose hole list passes artificial_split
SEEN_LISTS = {}


def gate_holes():
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate_v4 as V4
    base = X60.holes_of
    if getattr(base, 'x259', False):
        return

    def holes_of(cnf):
        fam, holes = base(cnf)
        k = id(holes)
        if k not in SEEN_LISTS and holes:
            SEEN_LISTS[k] = holes                     # keep the list alive so its id is not reused
            if P.artificial_split(holes, V4):        # X255's wrapper: real invariants inside
                SPLIT_LOCALS.update(id(h['local']) for h in holes)
        return fam, holes
    holes_of.x259 = True
    X60.holes_of = holes_of


def install():
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x191_tree_decline as X191
    base = X191.install

    def inst():
        base()
        X255.wrap()
        widened = P.inv_key
        if not getattr(widened, 'x259', False):

            def inv_key(lits, local, rounds=3):
                if not X255.IN_SPLIT[0] and id(local) not in SPLIT_LOCALS:
                    X255.IN_SPLIT[0] += 1             # not on a split list: real invariant (v7k22g's behaviour)
                    try:
                        return widened(lits, local, rounds)
                    finally:
                        X255.IN_SPLIT[0] -= 1
                return widened(lits, local, rounds)
            inv_key.x255 = True                        # X255.wrap() must not wrap above this one again
            inv_key.x259 = True
            P.inv_key = inv_key
        gate_holes()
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
    for o, n in (("'v7k22s'", "'v7k22d'"), ("'experiments.claude_x249_shape_first'", "'experiments.claude_x259_split_gated'"),
                 ("Path('experiments/results/x249-shape-first')", "Path('experiments/results/x259-split-gated')"),
                 ("'x248_pair_for_x249'", "'x248_pair_for_x259'")):
        assert o in code, o
        code = code.replace(o, n)
    g = {'Path': Path, 'json': json}
    exec(compile(code, 'x249_pair_for_x259', 'exec'), g)
    g['pair'](work, x246work, *pairs)


def main():
    if sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x259_split_gated', 'v7k17': 'experiments.claude_x248_gate_slice'})
        W.OUT = Path('experiments/results/x259-split-gated/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
