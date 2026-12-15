"""X256: X214's family pre-route slice scaled with the input (v7k22f), against v7k22.

X248: with the gate slice scaled (v7k22g = v7k22), sinz k = 4 n = 96 passes X214's family gate but the family pre-route
(X208.construct_f with order / sinz family proofs) then runs out of its fixed slice PRE = 6 s (minus the gate).
v7k22f = v7k22 with X214.PRE = min(8 s, 6 s + lines / 100,000) for the input at hand; everything else unchanged. Only
sources whose gate fires (order / sinz family wphp) and that need more than 6 s in the pre-route can differ.
Measured as X248: X246's 30 order / sinz grid points and the panels' wphp sources, then all of W6.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x256_pre_slice pair WORK X246WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x256_pre_slice w6 W6DIR WORK
  python3 -m experiments.claude_x256_pre_slice one CNF TRUTH OUTDIR NAME   (v7k22f worker)
Written by Opus (Claude Opus 5.5) for todo.md task X256.
"""
import json
from pathlib import Path
import sys


def pre_slice(lines):
    return min(8.0, 6.0 + lines / 100000)


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x214_v7k14 as X214
    X214.PRE = pre_slice(Path(cnf_path).read_bytes().count(b'\n'))
    import experiments.claude_x248_gate_slice as X248
    X248.worker(cnf_path, truth, outdir, name)


def pair(work, x246work, *pairs):
    src = Path('experiments/claude_x248_gate_slice.py').read_text()
    a = src.index('def pair(')
    b = src.index('def main(')
    code = src[a:b]
    code = code.replace("'v7k22g'", "'v7k22f'").replace("'v7k21b'", "'v7k22'")
    code = code.replace("'experiments.claude_x248_gate_slice'", "'experiments.claude_x256_pre_slice'").replace("'experiments.claude_x247_v7k21b'", "'experiments.claude_x248_gate_slice'")
    code = code.replace("Path('experiments/results/x248-gate-slice')", "Path('experiments/results/x256-pre-slice')")
    g = {'Path': Path, 'json': json}
    exec(compile(code, 'x248_pair_for_x256', 'exec'), g)
    g['pair'](work, x246work, *pairs)


def main():
    if sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x256_pre_slice', 'v7k17': 'experiments.claude_x248_gate_slice'})
        W.OUT = Path('experiments/results/x256-pre-slice/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
