"""Find quadratic slice covers on a translation transversal of a Boolean cubic."""
from argparse import ArgumentParser
from dataclasses import replace
from itertools import combinations, product
import json
from pathlib import Path

from . import cnf_palette_cubic_slice_cover as cover
from . import measure_cnf_palette_cubic_core as previous

# The six essential seven-bit tensors correspond to Cohen--Helminck Table 1.
# For f6 we use the isomorphic representative from the project's gap analysis.
FAMILIES = {
    'one triple': (7,), 'two-pair hinge': (19,13), 'independent triples': (7,56),
    'seven seeds': (35,21,14), '56 seeds': (21,37,41,38,26),
    'f5': (7,56,73), 'f6': (7,25,97,42), 'f7': (41,81,26,100),
    'f8': (7,25,97), 'f9': (7,56,73,82,100), 'f11': (35,21,14,49,28,42,73),
}


def data_spaces(rank, dimension):
    """List each subspace once using its reduced echelon basis with low pivots."""
    for pivots in combinations(range(rank),dimension):
        rest = [1<<i for i in range(rank) if i not in pivots]
        choices = []
        for pivot in pivots:
            tail = [bit for bit in rest if bit > 1<<pivot]
            choices.append([(1<<pivot)|v for v in cover.linear_images(tail)])
        yield from product(*choices)


def law_for(terms):
    rank = max(terms).bit_length()
    return previous.core.factor(previous.core.anf.Polynomial(rank+1,terms),previous.meter())


def discover(name, terms):
    law = law_for(terms)
    rank = len(law.forms)
    local = previous.meter(law.words)
    nearest = cover.minima.nearest(law,local)
    optimum = (1<<rank)-2*nearest.distance
    # Discovery has its own ledger. The saved cover is rechecked under the ordinary cap.
    run = previous.meter(law.words)
    run.limits = replace(run.limits,work=10**11)
    _,_,pairs,cubic = cover.phase.quadratic_coordinates(law,run)
    free = [(1<<i)|(1<<j) for i,j in pairs]
    truth = [(cubic>>v)&1 for v in range(1<<rank)]
    left = list(range(1<<len(free)))
    run.reserve(4*len(left)+(1<<rank)*(rank+12))
    cuts = []
    search = []
    for d in range(min(rank-1,5),0,-1):
        examined = usable = 0
        with cover.workspace(run):
            table = cover.polar_table(d,run)
            run.reserve(len(table)*6+2*(1<<rank)*(rank+8))
            for directions in data_spaces(rank,d):
                examined += 1
                run.visit('enumerate_slice_basis',d*rank*4+8)
                data = cover.cut_data(truth,rank,directions,free,run)
                if data is None:
                    continue
                usable += 1
                polars,columns = data
                mid = len(columns)//2
                low,high = cover.linear_images(columns[:mid]),cover.linear_images(columns[mid:])
                run.visit('build_slice_discovery_lookup',6*(len(low)+len(high)))
                flags = {}
                remaining = []
                for code in left:
                    j = low[code & (len(low)-1)] ^ high[code>>mid]
                    run.visit('try_slice_on_twist',12)
                    if j not in flags:
                        _,flags[j] = cover.slice_bound(j,polars,table,d,optimum,run)
                    if not flags[j]:
                        remaining.append(code)
                if len(remaining)<len(left):
                    cuts.append(list(directions))
                    left = remaining
                if not left:
                    break
        search.append(dict(dimension=d,examined=examined,usable=usable,remaining=len(left)))
        if not left:
            break
    if left:
        raise ValueError(f'{name} has {len(left)} unresolved local twists')
    witness = []
    if len(truth)-2*sum(truth)!=optimum:
        q = nearest.lift(0,0,run)
        witness = ([0] if q.constant else []) + list(previous.core.set_bits(q.slope))
        for i,row in enumerate(q.edges.neighbors):
            witness.extend((1<<i)|b for b in previous.core.set_bits(row & ((1<<i)-1)))
    proof = dict(rank=rank,terms=list(terms),bias=optimum,cuts=cuts,attaining_quadratic=witness)
    stats = dict(search=search,local_search_work=local.work,discovery_work=run.work,
                 discovery_peak_words=run.peak)
    return proof,stats


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--costs',type=Path)
    args = parser.parse_args()
    proofs,stats = {},{}
    for name,terms in FAMILIES.items():
        proofs[name],stats[name] = discover(name,terms)
    args.destination.write_text(json.dumps(proofs,sort_keys=True,indent=2)+'\n')
    if args.costs:
        args.costs.write_text(json.dumps(stats,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    main()
