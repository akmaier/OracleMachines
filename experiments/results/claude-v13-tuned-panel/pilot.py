import random, json, sys
from collections import Counter
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import sepchain, portstar
from experiments.measure_cnf_one_bit_bounds import oracle
rng = random.Random(777)   # pilot seed, not used by V13's frozen panel
out = {}
for fam, gen, sizes in (('sepchain', sepchain, (4, 8, 16, 32)), ('portstar', portstar, (4, 8, 12))):
    for size in sizes:
        for r in (2.0, 2.5, 3.0, 3.4):
            sat = sum(oracle(R.physical_normalize(list(gen(rng, size, r)), Counter())) for _ in range(12))
            out[f'{fam}_{size}_{r}'] = sat
            print(fam, size, r, sat, '/12', flush=True)
json.dump(out, open(sys.argv[1], 'w'))
