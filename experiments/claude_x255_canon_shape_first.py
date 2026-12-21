"""X255: the shape route first, with its canonical ordering, on single-class wphp whose holes are commander / bubble sized (v7k22c).

X249 (negative) found that its shape-first arm (v7k22s) ran without the canonical hole ordering and suggested applying
X87.order_hole + X122.walk explicitly at the start of the shape route. Measured here: that ordering was not missing
because tree+canon prepares the holes, but because X249's patch disabled it. X249 wrapped X125.inv_key with a caller test
(sys._getframe(1) is 'artificial_split'); the chain's X191.install then wrapped inv_key again (the relabeling memo), so
the caller X249 saw was always X191's wrapper. artificial_split therefore got the hole-unique keys too, returned False,
and neither the shape route nor the tree route ordered the holes (stage log on commander k = 2, n = 32: 'shape_first'
and 'tree', no '+canon', where v7k22g logs 'tree+canon' and 'shape+canon').
v7k22c = v7k22g (X248) with the same widened step-2b test, installed so that it cannot reach the split test: after each of
the chain's X191.install calls, inv_key is wrapped outermost (above the memos, which then only ever store real invariants) and
returns a hole-unique key for commander / bubble sized holes (local clause count = X213.hole_size(enc, k, m), k = 2-8)
except while X125.artificial_split runs (a flag set by a wrapper of artificial_split). The test therefore sees more than
one class and v7j's shape slice (8 s) runs first; inside it, v7j's shape() applies X87.order_hole and the per-class
X122.walk exactly as shape+canon does in v7k22g (artificial_split sees the real invariants). Everything else is v7k22g.
Measured against v7k22g: X246's 90 grid points (sources regenerated and digest-checked against X246's run.jsonl), one
paired run, two more for changed verdicts (X249's pairing code); all of W6 (X238's harness) if the grid shows no stable
loss.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x255_canon_shape_first grid X246WORK                (regenerate X246's sources)
  python3 -m experiments.claude_x255_canon_shape_first pair WORK X246WORK
  python3 -m experiments.claude_x255_canon_shape_first w6 W6DIR WORK
  python3 -m experiments.claude_x255_canon_shape_first one CNF TRUTH OUTDIR NAME   (v7k22c worker)
Written by Opus (Claude Opus 5.5) for todo.md task X255.
"""
import hashlib
import json
from pathlib import Path
import sys

ENCS = ('commander', 'bubble')


IN_SPLIT = [0]
SEEN = {}


def wrap():
    """(Re)place the widened inv_key outermost. X191.install runs more than once in the chain (each run puts a new
    relabeling memo over the current inv_key), so this runs after every X191.install: a memo left above the widened key
    would cache the hole-unique keys of the step-2b test and hand them to artificial_split. Below the outermost
    wrapper every call is made with IN_SPLIT set, so every memo stores real invariants only."""
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x213_family_pre as X213

    def shape_sized(lits, local):
        key = (len(lits), len(local))
        if key not in SEEN:
            SEEN[key] = any(X213.hole_size(e, k, len(lits)) == len(local) for e in ENCS for k in range(2, 9))
        return SEEN[key]
    if not getattr(P.inv_key, 'x255', False):
        base_inv = P.inv_key

        def inv_key(lits, local, rounds=3):
            if not IN_SPLIT[0] and shape_sized(lits, local):
                return ('x255', id(lits), id(local))
            return base_inv(lits, local, rounds)
        inv_key.x255 = True
        P.inv_key = inv_key
    if not getattr(P.artificial_split, 'x255', False):
        base_split = P.artificial_split

        def artificial_split(holes, V4):
            IN_SPLIT[0] += 1
            try:
                return base_split(holes, V4)
            finally:
                IN_SPLIT[0] -= 1
        artificial_split.x255 = True
        P.artificial_split = artificial_split


def install():
    import experiments.claude_x191_tree_decline as X191
    base = X191.install

    def inst():
        base()
        wrap()
    X191.install = inst


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x248_gate_slice as X248
    X248.worker(cnf_path, truth, outdir, name)


def grid(x246work):
    import experiments.claude_x246_wphp_stops as X246
    d = Path(x246work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    n = 0
    for r in map(json.loads, open('experiments/results/x246-wphp-stops/run.jsonl')):
        cnf = X246.build(r['enc'], r['k'], r['n'])
        nv = max(abs(l) for c in cnf for l in c)
        raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
        assert hashlib.sha256(raw).hexdigest() == r['sha256'], r
        (d / f"{r['enc']}_{r['k']}_{r['n']}.cnf").write_bytes(raw)
        n += 1
    print(f'{n} sources regenerated, digests match X246')


def pair(work, x246work, *pairs):
    src = Path('experiments/claude_x249_shape_first.py').read_text()
    a = src.index('\ndef pair(')                                 # line starts: X249's pair() quotes 'def main(' itself
    b = src.index('\ndef main(')
    code = src[a + 1:b]
    for o, n in (("'v7k22s'", "'v7k22c'"), ("'experiments.claude_x249_shape_first'", "'experiments.claude_x255_canon_shape_first'"),
                 ("Path('experiments/results/x249-shape-first')", "Path('experiments/results/x255-canon-shape-first')"),
                 ("'x248_pair_for_x249'", "'x248_pair_for_x255'")):
        assert o in code, o
        code = code.replace(o, n)
    g = {'Path': Path, 'json': json}
    exec(compile(code, 'x249_pair_for_x255', 'exec'), g)
    g['pair'](work, x246work, *pairs)


def main():
    if sys.argv[1] == 'grid':
        grid(sys.argv[2])
    elif sys.argv[1] == 'pair':
        pair(sys.argv[2], sys.argv[3], *sys.argv[4:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x255_canon_shape_first', 'v7k17': 'experiments.claude_x248_gate_slice'})
        W.OUT = Path('experiments/results/x255-canon-shape-first/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
