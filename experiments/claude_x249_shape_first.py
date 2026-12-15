"""X249: v7j's shape route first on single-class wphp whose holes are commander / bubble sized (v7k22s).

X246: on commander / bubble wphp, v7j's step 2b runs tree+canon (2.3-3.8 s) and construct (0.6-1.6 s), which decline,
before shape+canon, the route that certifies these classes; v7j tries the shape slice first (X124) only when the holes
fall into more than one isomorphism class (len({inv_key}) > 1).
v7k22s = v7k22g (X248) with that test widened: X125.inv_key is wrapped so that, when it is called by step 2b's mixed-class
test (any caller but artificial_split) on a hole whose local clause count equals X213.hole_size('commander' or 'bubble',
k, m) for some k = 2-8 (m = the hole's pigeon count), it returns a key unique to the hole, so the test sees > 1 class
and the shape slice runs first. artificial_split (canonical ordering) still sees the real invariants. Everything else
is v7k22g's code; a source whose holes match no commander / bubble size runs exactly as in v7k22g.
Measured against v7k22g: X246's 90 grid points, the panels' wphp sources (X195-X243), one paired run, two more for
changed verdicts; all of W6 (X238's harness).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x249_shape_first pair WORK X246WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x249_shape_first w6 W6DIR WORK
  python3 -m experiments.claude_x249_shape_first one CNF TRUTH OUTDIR NAME   (v7k22s worker)
Written by Opus (Claude Opus 5.5) for todo.md task X249.
"""
import json
from pathlib import Path
import sys

ENCS = ('commander', 'bubble')


def install():
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x213_family_pre as X213
    base = P.inv_key
    seen = {}

    def shape_sized(lits, local):
        key = (len(lits), len(local))
        if key not in seen:
            seen[key] = any(X213.hole_size(e, k, len(lits)) == len(local) for e in ENCS for k in range(2, 9))
        return seen[key]

    def inv_key(lits, local, rounds=3):
        if sys._getframe(1).f_code.co_name != 'artificial_split' and shape_sized(lits, local):
            return ('x249', id(lits), id(local))
        return base(lits, local, rounds)
    P.inv_key = inv_key


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x248_gate_slice as X248
    X248.worker(cnf_path, truth, outdir, name)


def pair(work, x246work, *pairs):
    src = Path('experiments/claude_x248_gate_slice.py').read_text()
    a = src.index('def pair(')
    b = src.index('def main(')
    code = src[a:b].replace("if r['enc'] in ('order', 'sinz'):", "if True:")
    code = code.replace("'v7k22g'", "'v7k22s'").replace("'v7k21b'", "'v7k22g'")
    code = code.replace("'experiments.claude_x248_gate_slice'", "'experiments.claude_x249_shape_first'").replace("'experiments.claude_x247_v7k21b'", "'experiments.claude_x248_gate_slice'")
    code = code.replace("Path('experiments/results/x248-gate-slice')", "Path('experiments/results/x249-shape-first')")
    g = {'Path': Path, 'json': json}
    exec(compile(code, 'x248_pair_for_x249', 'exec'), g)
    g['pair'](work, x246work, *pairs)


def main():
    if sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x249_shape_first', 'v7k17': 'experiments.claude_x248_gate_slice'})
        W.OUT = Path('experiments/results/x249-shape-first/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
