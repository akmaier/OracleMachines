"""X248: X214's family gate with a slice scaled to the input (v7k22g), against v7k21b.

X246: X214's family gate (W84.pigeon_family, X56.p0, X60.holes_of, X213.possible) runs in a fixed 1.0 s slice (X214.GATE)
that runs out on order / sinz wphp at 0.29-0.33 M clauses (detect alone: 1.04 s on order k = 3 n = 80) (order k = 3 n = 80, k = 4 n = 64; sinz k = 4 n = 96), so the
family pre-route, the route that certifies these classes, never starts. X226: on W6 the gate costs 0.01 s median.
v7k22g = v7k21b (X247) with X214.GATE = min(3 s, max(1 s, lines / 200,000)) for the input at hand (its line count, read
before the worker starts); everything else unchanged. Only sources above 200,000 lines can differ.
Measured: (a) X246's 30 order / sinz grid points and the panels' wphp sources (X195-X243), one paired run, two more for
changed verdicts (X240's pairing code with the family filter set to wphp / the grid); (b) all of W6 (X238's harness).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x248_gate_slice pair WORK X246WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x248_gate_slice w6 W6DIR WORK
  python3 -m experiments.claude_x248_gate_slice one CNF TRUTH OUTDIR NAME   (v7k22g worker)
Written by Opus (Claude Opus 5.5) for todo.md task X248.
"""
import hashlib
import json
from pathlib import Path
import sys


def gate_slice(lines):
    return min(3.0, max(1.0, lines / 200000))


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x214_v7k14 as X214
    X214.GATE = gate_slice(Path(cnf_path).read_bytes().count(b'\n'))
    import experiments.claude_x247_v7k21 as X247
    X247.worker_b(cnf_path, truth, outdir, name)


def pair(work, x246work, *pairs):
    src = Path('experiments/claude_x240_v7k19.py').read_text()
    for o, n in (("if r['family'] == 'adder_chain':", "if r['family'] == 'wphp':"), ("'pair.jsonl'", "'panels.jsonl'"), ("'pair.json'", "'panels.json'")):
        assert o in src
        src = src.replace(o, n)
    # the X246 grid's order / sinz points as an extra 'set'
    o = "    def one_pair(it, k, tag):"
    assert o in src
    src = src.replace(o, """    for r in map(json.loads, open('experiments/results/x246-wphp-stops/run.jsonl')):
        if r['enc'] in ('order', 'sinz'):
            p = Path(X246WORK) / 'src' / f"{r['enc']}_{r['k']}_{r['n']}.cnf"
            assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']
            items.append(dict(set='x246', id=f"{r['enc']}_{r['k']}_{r['n']}", truth=False, path=str(p)))
""" + o)
    src = src.replace("'v7k19'", "'v7k22g'").replace("'v7k18'", "'v7k21b'")
    g = {'__name__': 'x240_for_x248', 'X246WORK': x246work}
    exec(compile(src, 'x240_for_x248', 'exec'), g)
    g['ARMS'].clear()
    g['ARMS'].update({'v7k22g': 'experiments.claude_x248_gate_slice', 'v7k21b': 'experiments.claude_x247_v7k21b'})
    g['OUT'] = Path('experiments/results/x248-gate-slice')
    g['pair'](work, *pairs)


def main():
    if sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x248_gate_slice', 'v7k17': 'experiments.claude_x247_v7k21b'})
        W.OUT = Path('experiments/results/x248-gate-slice/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
