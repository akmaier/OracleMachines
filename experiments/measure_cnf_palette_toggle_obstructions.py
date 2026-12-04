"""Audit the trace-plus-power loss and find alternative partitions for the other edits."""
from argparse import ArgumentParser
from itertools import combinations
import json
from math import comb
from pathlib import Path

from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_cubic_profiles as cubic
from . import measure_cnf_palette_binomial_profiles as sparse
from .cnf_palette_toggle_obstructions import intrinsic_loss, weighted_intrinsic_loss


def split_rank(s, edits):
    """Direct elimination on all nonclean triples after splitting the Frobenius axes.

    Each entry (i,j) is the conjugate at i of the slope coefficient at j-i.
    Scalar extension makes all s conjugate coordinates independent. Each triple
    receives six possible entries. Each edit removes its oriented mark terms.
    This verifier uses no defect formula or graph reduction.
    """
    changed = {edits} if isinstance(edits,int) else set(edits)
    axes = range(s)
    position = [[1 << (i*(s-3) + ((j-i) % s)-2) if 2 <= (j-i) % s <= s-2 else 0
                 for j in axes] for i in axes]
    pivots = {}
    triples = reductions = 0
    for i, j, k in combinations(axes, 3):
        if j-i == 1 or k-j == 1 or k-i == s-1:
            continue
        triples += 1
        word = 0
        for a,b,c in ((i,j,k),(j,k,i),(k,i,j)):
            if (b-a) % s not in changed:
                word ^= position[a][c]
            if (c-a) % s not in changed:
                word ^= position[a][b]
        while word:
            top = word.bit_length()-1
            if top not in pivots:
                pivots[top] = word
                break
            word ^= pivots[top]
            reductions += 1
    return dict(rank=len(pivots), triples=triples, row_xors=reductions)


def collect_repairs(s, limit):
    """Record the first constant-residue witness for each intrinsically viable edit."""
    k = cubic.mark_lower_bound(s)
    if s*(s-3+k*(s-4)-k*(k-1)//2) != comb(s,3):
        raise ValueError('an exactly tight width is required for the exclusion screen')
    blocked = {h: loss for h in range(2,s-1) if (loss := intrinsic_loss(s,h))}
    eligible = set(range(2,s-1))-blocked.keys()
    first_seed = {}
    trials = []
    for seed in range(47101,47101+limit):
        screen = minor.first_block_repairs(s,seed=seed)
        passing = [h for h,d in screen['deficits'].items() if d == 0]
        for h in passing:
            if h in eligible:
                first_seed.setdefault(h,seed)
        trials.append(dict(seed=seed,passing=passing,prefix_rank=screen['prefix_rank'],
                           quotient_rows=screen['quotient_rows'],prefix_xors=screen['prefix_reductions']))
        if eligible == first_seed.keys():
            break
    return dict(width=s,intrinsic_losses=blocked,first_passing_seed=first_seed,
                unresolved_at_one=sorted(eligible-first_seed.keys()),trials=trials)


def small_full_repairs(s):
    screen = collect_repairs(s,64)
    layout = cyclic.OrbitLayout(s)
    full = {}
    for trial in screen['trials']:
        parts,_ = minor.partition_edits(s,0,trial['seed'])
        for h in trial['passing']:
            if h in full:
                continue
            supports = [tuple(sorted(set(parts[0])^{h})),*parts[1:]]
            if cyclic.cyclic_certificate(s,supports,layout=layout)['full']:
                full[h] = trial['seed']
    eligible = set(layout.indices)-screen['intrinsic_losses'].keys()
    return dict(width=s,seed_trials=len(screen['trials']),full=full,
                unresolved=sorted(eligible-full.keys()),
                intrinsic_losses=screen['intrinsic_losses'])


def physical_controls():
    measured = []
    for s,edits in ((11,(2,4)),(22,(7,10,11)),(36,(2,9,12,17,18)),(37,(12,18))):
        _,law = sparse.prior.first_field(s)
        bases = cubic.frobenius_basis(s,law)
        for h in edits:
            amplitudes = [1]
            if s >= 36:
                amplitudes.append(2)
                if 2*h == s:
                    amplitudes.append(2 ^ sparse.prior.linear(bases[h],2))
            for amplitude in amplitudes:
                support = [(d,1 ^ (amplitude if d == h else 0)) for d in range(2,s-1)]
                maps = sparse.make_maps([support],bases,law)
                chart = cubic.CubicChart(maps,s,law)
                gained = len(chart.pivots)-s*(s-3)
                loss = (intrinsic_loss(s,h) if s < 36 else
                        weighted_intrinsic_loss(s,h,amplitude,law))
                if gained != s*(s-4)-loss:
                    raise AssertionError((s,h,amplitude,gained,loss))
                measured.append(dict(width=s,edit=h,amplitude=hex(amplitude),
                                     gain=gained,row_xors=chart.row_xors))
    return measured


def measure():
    split = []
    for s in range(4,42):
        # Reflection exchanges h and -h in this split matrix. Test both
        # orientations explicitly to catch index-sign errors in the classifier.
        for h in range(2,s-1):
            direct = split_rank(s,h)
            loss = s*(s-4)-direct['rank']
            if loss != intrinsic_loss(s,h):
                raise AssertionError((s,h,loss,intrinsic_loss(s,h)))
            split.append(dict(width=s,edit=h,loss=loss,**direct))
    return dict(split_eliminations=split,physical_controls=physical_controls(),
                small_partitions=[small_full_repairs(s) for s in (11,22)],
                partition_screens=[collect_repairs(s,64) for s in (82,191)],
                width_785_intrinsic_losses={h:d for h in range(2,784) if (d:=intrinsic_loss(785,h))})


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    result = measure()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
