"""U19-05: complete the Golomb m = 11, L = 71 split (AR9 depth 10: 1,014 refuted; T19-11 depth 16: 639 refuted; one
sub-case capped: positions 1-16 unmarked) and check it as one certificate.
  split3   the capped sub-case split on positions 17-22 (64 cases), V89 per case, 600 s cap; seeded order.
  build    every leaf of the split tree (sep = mark variables of positions 1..22 in order; a leaf assigns a prefix of it)
           refuted again by V89 (source + leaf units), proof hinted by AN6.hint_fast against source + units, written as
           verifier v18's 'oracle-cert-18' kind 'split_tree_hinted' (NAME.cnf beside it), then checked by
           verifier/verify_certificate_v18.py in a separate process.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_05_golomb_tree split3 | build WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-05.
"""
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/u19-05-golomb-tree')


def split3():
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    pre = [-(p + 1) for p in range(1, 17)]
    subs = [[v if b else -v for v, b in zip([p + 1 for p in range(17, 23)], bits)] for bits in product((0, 1), repeat=6)]
    random.Random('u19-05').shuffle(subs)
    g = [list(c) for c in AL4.golomb(11, 71)]
    log = (OUT / 'split3.jsonl').open('w')
    for s3 in subs:
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(g + [[l] for l in pre + s3], Counter()), 600.0)
        except V93.Slice:
            r = None
        row = dict(prefix=pre, sub=s3, result=r[0] if r else 'capped', cpu=round(time.process_time() - t, 2))
        log.write(json.dumps(row) + '\n')
        log.flush()
        print(json.dumps(row), flush=True)


if __name__ == '__main__':
    split3() if sys.argv[1] == 'split3' else build(sys.argv[2])
