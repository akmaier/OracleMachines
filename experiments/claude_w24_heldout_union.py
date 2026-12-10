"""W24: held-out cold union.

W6's protocol and routes, unchanged (W8 -> V67 -> CDCL; fresh process per
attempt under RLIMIT_CPU 10 s; certificates and models checked by the
standalone verifiers on the attempted presentation's DIMACS bytes), on
sources frozen after W6 that neither route was built on:
  W10 (216, orientation held-out), W14 (116, phase held-out), W21 (72,
  held-out at-most-one encodings), W22 (16, adder / order), W23 (48).
Grouped by normalized source hash; one row per source.

Run from the repository root:
  python3 -m experiments.claude_w24_heldout_union WORKDIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task W24.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys

import experiments.claude_w6_cold_union as W6
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w24-heldout-union')


def presentations():
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w10_orientation_heldout as W10
    import experiments.claude_w14_phase_heldout as W14
    import experiments.claude_w21_heldout_amo as W21
    import experiments.claude_w23_local_exclusions as W23
    saved = dict(W21.ENC)                             # W107: W23.instances and the W22 part below clear W21.ENC
    out = [('w10', f'{e}_{k}_{n}_{int(s)}_{p}', cnf, s) for e, k, n, s, p, cnf in W10.items()]
    out += [('w14', f'{f}:{n}:{p}', raw, t) for f, n, p, raw, t in
            W14.items(json.loads(W14.MANIFEST.read_text())['truths'])]
    out += [('w21', f'{f}_{n}', raw, t) for f, q, n, t, raw in W21.items()]
    out += [('w23', f'{e}_{q}_{n}_{int(s)}', raw, s) for e, q, n, s, raw in W23.instances()]
    W21.ENC.clear()
    W21.ENC.update(adder=lambda vs, fresh: V72.enc_adder(vs, 1, fresh), order=lambda vs, fresh: V72.enc_order(vs, 1, fresh))
    try:
        rng = random.Random(20261222)                 # W22's instances, regenerated as in its module
        for q, n in ((3, 41), (5, 61)):
            for enc in ('adder', 'order'):
                for sat in (False, True):
                    m = n if not sat else n - n % q
                    raw = W21.instance(rng, m, q, enc, 0, sat)
                    out.append(('w22', f'{enc}_{q}_{m}_{int(sat)}', raw, sat))
                    out.append(('w22', f'{enc}_renamed_{q}_{m}_{int(sat)}', V88.rename([tuple(c) for c in raw], f'w22:{enc}:{q}:{sat}'), sat))
    finally:
        W21.ENC.clear()
        W21.ENC.update(saved)
    return out


def main(work_dir, jobs):
    wd = Path(work_dir)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    by = defaultdict(list)
    first = {}
    for g, n, raw, t in presentations():
        h = source_hash(R.physical_normalize([tuple(c) for c in raw], Counter()))
        if h not in first:
            first[h] = f'{len(first):05d}'
            (wd / 'src' / f'{first[h]}.cnf').write_text(W6.dimacs([list(c) for c in raw]))
        by[h].append(dict(run=g, group=g, panel=g, name=n, truth=t, frozen_decided=None))
    sources = []
    for h, al in by.items():
        ts = {a['truth'] for a in al if a['truth'] is not None}
        sources.append(dict(id=first[h], sha256=h, truth=ts.pop() if len(ts) == 1 else None, truth_conflict=len(ts) > 0,
                            aliases=al))
    (wd / 'sources.json').write_text(json.dumps(sources))
    print(f'{sum(len(v) for v in by.values())} presentations, {len(sources)} sources', flush=True)
    W6.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    W6.run(work_dir, jobs)
    W6.summarize()


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
