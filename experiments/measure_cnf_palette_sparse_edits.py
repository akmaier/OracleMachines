"""Measure compulsory losses on sparse edits and test the same two edits at tight widths."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from math import gcd
from pathlib import Path
from tempfile import TemporaryDirectory

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from .cnf_palette_toggle_obstructions import sparse_edit_loss
from .measure_cnf_palette_toggle_obstructions import split_rank
from .measure_cnf_palette_toggle_witnesses import verify_factors


def pair_census(s):
    exact_losses = []
    symmetric_bounds = []
    hist = Counter()
    reduced = Counter()
    for a,b in combinations(range(2,s-1),2):
        if a+b == s:
            symmetric_bounds.append([a,b,gcd(a,s)])
            continue
        row = sparse_edit_loss(s,(a,b))
        hist[row['loss']] += 1
        reduced[row['surviving_distances']] += 1
        if row['loss']:
            exact_losses.append([a,b,row['loss']])
    return dict(width=s,exact_histogram=dict(hist),surviving_distance_histogram=dict(reduced),
                nonsymmetric_nonzero_losses=exact_losses,symmetric_lower_bounds=symmetric_bounds)


def verify_reduction():
    rows = []
    for s,edits in ((64,(2,3)),(64,(16,32)),(65,(21,23)),(65,(2,32)),
                    (66,(16,33)),(66,(2,22)),(100,(2,3,7)),(100,(25,50,75,2))):
        reduced = sparse_edit_loss(s,edits)
        full = split_rank(s,edits)
        if reduced['loss'] != s*(s-4)-full['rank']:
            raise AssertionError((s,edits,reduced,full))
        rows.append(dict(width=s,edits=edits,reduced=reduced,direct=full))
    return rows


def fixed_pair(s,executable):
    layout = cyclic.OrbitLayout(s)
    attempts = []
    for seed in range(47101,47165):
        parts,_ = minor.partition_edits(s,0,seed)
        parts[0] = tuple(sorted(set(parts[0])^{2,3}))
        selected,missing = minor.constant_minor(layout,parts)
        attempt = dict(seed=seed,missing_at_one=missing)
        attempts.append(attempt)
        if missing:
            continue
        rows = minor.minor_rows(layout,parts,selected)
        factors = verify_factors(executable,rows,s,48999+s)
        attempt['factors'] = factors
        if all(r['verified'] for r in factors):
            return dict(width=s,covered=True,marks=len(parts),terms=sum(map(len,parts)),
                        supports=parts,minor_size=len(rows),attempts=attempts)
    return dict(width=s,covered=False,attempts=attempts)


def measure(executable):
    finite = [[s,s*(s-4)-split_rank(s,(2,3))['rank']] for s in range(5,64)]
    return dict(fixed_pair_small_losses=finite,rank_controls=verify_reduction(),pairs=pair_census(785),
                fixed_pair_libraries=[fixed_pair(s,executable) for s in (11,22,82,191)])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        result = measure(minor.build_native(temp))
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
