"""Offline LP search for exact signed-quadratic Walsh witnesses on a catalogued cubic donor."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations
import json
from math import lcm
from pathlib import Path

from . import cnf_palette_cubic_phase_certificate as phase
from . import measure_cnf_palette_cubic_core as previous


def exact_positive_weights(columns,values):
    """Solve an integer system on the proposed LP basis with fraction-free elimination."""
    m,k = columns.shape
    rows = [list(map(int,row))+[int(t)] for row,t in zip(columns,values)]
    divisor = 1
    for j in range(k):
        pivot = next(i for i in range(j,m) if rows[i][j])
        rows[j],rows[pivot] = rows[pivot],rows[j]
        row = rows[j]
        for i in range(j+1,m):
            target = rows[i]
            coefficient = target[j]
            target[j:] = [0]+[(row[j]*x-coefficient*y)//divisor
                               for x,y in zip(target[j+1:],row[j+1:])]
        divisor = row[j]
    if any(row[-1] for row in rows[k:]):
        raise ValueError('inconsistent LP basis')
    weights = [Fraction(0)]*k
    for j in reversed(range(k)):
        residual = Fraction(rows[j][-1])-sum(x*y for x,y in zip(rows[j][j+1:k],weights[j+1:]))
        weights[j] = residual/rows[j][j]
    if any(v<=0 for v in weights):
        raise ValueError('LP basis lacks exact positive weights')
    return weights


def discover(family='rank-seven extension', dictionary_size=22000):
    import numpy as np
    from scipy.optimize import linprog
    prior_path = Path(__file__).parent/'results/cnf-palette-cubic-symmetry/build.json'
    donor = next(d for d in json.loads(prior_path.read_text())['donors'] if d['family']==family)
    rank,terms = donor['rank'],donor['terms']
    law = previous.core.factor(previous.core.anf.Polynomial(rank+1,tuple(terms)),previous.meter())
    generators = donor['linear_generators']
    classes,_ = phase.quotient_orbits(law,generators,previous.meter())
    axes,_,pairs,cubic = phase.quadratic_coordinates(law,previous.meter())
    n = 1<<rank
    bound = n-2*donor['distance']
    monomials = [1<<i for i in range(rank)]+[(1<<i)|(1<<j) for i,j in combinations(range(rank),2)]
    sign_bit = 1<<len(monomials)
    masks = np.array([sum(int((x&t)==t)<<i for i,t in enumerate(monomials)) for x in range(n)],dtype=np.uint32)
    rng = np.random.default_rng(20261203)
    codes = np.r_[np.arange(n,dtype=np.uint32),rng.integers(0,sign_bit,dictionary_size,dtype=np.uint32)]
    atoms = 1-2*(np.bitwise_count(masks[:,None]&codes[None,:])%2).astype(np.int8)
    base = [0]+[1<<i for i in range(rank)]
    scale = 256
    result = []
    for code in sorted(classes):
        truth = phase.representative_truth(code,cubic,pairs,axes,previous.meter())
        spectrum = phase.symmetry.walsh(truth,rank,previous.meter())
        target = np.array([n-2*spectrum[0]]+[-2*v for v in spectrum[1:]],dtype=np.int64)
        at = int(np.argmax(np.abs(target)))
        signs = np.sign(target[at])*atoms[at,base].astype('int64')
        residual = target*scale-atoms[:,base]@signs
        if abs(target[at])==bound:
            flip = atoms[at,:]*np.sign(target[at])
            dictionary = atoms*flip
            signed_codes = codes.astype('uint64')+(flip<0).astype('uint64')*sign_bit
        else:
            dictionary = np.concatenate((atoms,-atoms),axis=1)
            signed_codes = np.r_[codes.astype('uint64'),codes.astype('uint64')+sign_bit]
        solution = linprog(np.ones(dictionary.shape[1]),A_eq=dictionary,b_eq=residual,
                           bounds=(0,None),method='highs-ds')
        if not solution.success:
            raise ValueError(solution.message)
        chosen = np.nonzero(solution.x>1e-7)[0]
        weights = {}
        for j,w in zip(chosen,exact_positive_weights(dictionary[:,chosen],residual)):
            key = int(signed_codes[j])
            weights[key] = weights.get(key,0)+w/scale
        for j,sign in zip(base,signs):
            key = j+(sign_bit if sign<0 else 0)
            weights[key] = weights.get(key,0)+Fraction(1,scale)
        denom = lcm(*(w.denominator for w in weights.values()))
        result.append(dict(representative=code,denominator=str(denom),
                           atoms=[[a,str(int(w*denom))] for a,w in sorted(weights.items())]))
    certificate = dict(rank=rank,triples=terms,generators=generators,bias_sum=bound,representatives=result)
    phase.compile_donor(law,certificate,previous.meter())
    return certificate


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--family',default='rank-seven extension')
    parser.add_argument('--dictionary-size',type=int,default=22000)
    args = parser.parse_args()
    output = json.dumps(discover(args.family,args.dictionary_size),separators=(',',':'),sort_keys=True)
    args.destination.write_text(output.replace('],[','],\n[').replace('},{','},\n{')+'\n')
