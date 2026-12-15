"""X232: X224's bubble family pre-route added to v7k19 (v7k19b), measured on all of W6 and on the panels' wphp sources.

X224: a bubble-only family pre-route (stored bubble hole proofs from X216 / X224's tables, built offline and checked)
certifies 8 / 12 bubble UNSAT sources (v7jF2: 6) at 1.7-6.5 s; its cost on non-bubble sources with matching hole sizes
was not measured. v7k19b = v7k19 (X240) with X224.install() (bubble entries from X224 / X216's entry files, loaded per
entry) and X213.PRE_ENCS = ('order', 'sinz', 'bubble'), so X214's family gate also fires on bubble holes and its pre-route
uses the stored bubble proofs; everything else is v7k19. The table entries live outside git (X224 / X216's entries/
directories, ~110 MB, hashes in their build.json); the route's certificates are oracle-cert-4 and are checked in
process by verifier v4 and replayed by v11 (delegating to v4 through v10 / v9 / v8 / v7).
Measured: v7k19b vs v7k19 on (a) the wphp sources of the panels X195-X240 (bytes hash-checked), one paired run, two
more for changes; (b) all of W6 with X227's W6 harness.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x232_bubble_pre panels WORK x195-heldout2=DIR ...
  python3 -m experiments.claude_x232_bubble_pre w6 W6DIR WORK
  python3 -m experiments.claude_x232_bubble_pre one CNF TRUTH OUTDIR NAME   (v7k19b worker)
Written by Opus (Claude Opus 5.5) for todo.md task X232.
"""
import sys
from pathlib import Path


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x213_family_pre as X213
    import experiments.claude_x224_bubble_proofs as X224
    X224.install()
    X213.PRE_ENCS = ('order', 'sinz', 'bubble')
    import experiments.claude_x240_v7k19 as X240
    X240.worker(cnf_path, truth, outdir, name)


def main():
    if sys.argv[1] == 'panels':
        import experiments.claude_x240_v7k19 as X240
        import json
        X240.ARMS.clear()
        X240.ARMS.update({'v7k19': 'experiments.claude_x232_bubble_pre', 'v7k18': 'experiments.claude_x240_v7k19'})
        X240.OUT = Path('experiments/results/x232-bubble-pre')
        fam = {'adder_chain': 'wphp'}
        # reuse X240.pair with the family filter switched to wphp
        src = Path('experiments/claude_x240_v7k19.py').read_text()
        assert "if r['family'] == 'adder_chain':" in src
        code = src.replace("if r['family'] == 'adder_chain':", "if r['family'] == 'wphp':").replace("'pair.jsonl'", "'panels.jsonl'").replace("'pair.json'", "'panels.json'")
        g = {'__name__': 'x240_for_x232'}
        exec(compile(code, 'x240_for_x232', 'exec'), g)
        g['ARMS'].clear()
        g['ARMS'].update({'v7k19': 'experiments.claude_x232_bubble_pre', 'v7k18': 'experiments.claude_x240_v7k19'})
        g['OUT'] = Path('experiments/results/x232-bubble-pre')
        g['pair'](sys.argv[2], *sys.argv[3:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x232_bubble_pre', 'v7k17': 'experiments.claude_x240_v7k19'})
        W.OUT = Path('experiments/results/x232-bubble-pre/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
