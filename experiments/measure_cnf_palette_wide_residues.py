"""Probe the nonconstant residues of the 143-mark width-785 library."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cnf_palette_block_relations as block
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from .measure_cnf_palette_block_relations import fixed_blocks


@lru_cache(maxsize=1)
def chart():
    return block.ExteriorColumns(785,fixed_blocks(785,47101))


def certify(job):
    f,exe = job
    attempts = []
    for seed in range(52001,52004):
        attempts.append(block.factor_border_probe(chart(),f,exe,seed))
        if attempts[-1]['full']:
            break
    return dict(factor=hex(f),degree=f.bit_length()-1,attempts=attempts)


def measure(exe,workers):
    factors = cyclic.rotation_factors(785)[1:]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(certify,[(f,str(exe)) for f in factors]))


def ledger(records):
    supports = fixed_blocks(785,47101)
    factors = {hex(f) for f in cyclic.rotation_factors(785)[1:]}
    full = {row['factor'] for row in records if row['attempts'][-1]['full']}
    if full==factors:
        product = 3  # include z+1, checked in the binary ledger
        for f in full:
            product = cyclic.product(product,int(f,16))
        if product != ((1 << 785)|1):
            raise AssertionError('certified factors do not exhaust the rotation polynomial')
    cubic_dimensions = comb(785,3)
    shortfall = cubic_dimensions-minor.cubic.cubic_rank_bound(785,len(supports)-1)
    return dict(width=785,seed=47101,edits_in_block_zero=[2,3],marks=len(supports),
                terms=sum(map(len,supports)),supports=supports,total_nonbinary_factors=len(factors),
                cubic_dimensions=cubic_dimensions,shortfall_with_one_fewer_mark=shortfall,
                all_nonbinary_full=full==factors,records=records)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--workers',type=int,default=2)
    args = parser.parse_args()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as temp:
        records = measure(minor.build_native(temp),args.workers)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        path = Path(temp)/'result.json'
        path.write_text(json.dumps(ledger(records),sort_keys=True,indent=2)+'\n')
        path.replace(args.output)
