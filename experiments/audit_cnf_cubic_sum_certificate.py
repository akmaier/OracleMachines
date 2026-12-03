"""Independent pointwise audit of the published cubic Walsh proofs, using only the standard library."""
from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path


def audit(certificate):
    if not __debug__:
        raise RuntimeError('the independent audit requires Python assertions')
    r = certificate['rank']
    n = 1<<r
    axes = [1<<i for i in range(r)]
    pairs = [a|b for a,b in combinations(axes,2)]
    def truth(terms):
        return sum((sum((x&t)==t for t in terms)%2)<<x for x in range(n))
    cubic = truth(certificate['triples'])
    def coefficients(table):
        return sum(((table ^ (table>>(p&-p)) ^ (table>>(p^(p&-p))) ^ (table>>p))&1)<<j
                   for j,p in enumerate(pairs))
    derivatives = {}
    for a in axes:
        moved = sum(((cubic>>(x^a))&1)<<x for x in range(n))
        row = coefficients(moved^cubic)
        while row:
            bit = row.bit_length()-1
            if bit not in derivatives:
                derivatives[bit] = row
                break
            row ^= derivatives[bit]
    assert len(derivatives)==r
    free = [j for j in range(len(pairs)) if j not in derivatives]
    pivots = sorted(derivatives,reverse=True)
    full_truths = [cubic]
    for j in free:
        pair = truth([pairs[j]])
        full_truths += [v^pair for v in full_truths]
    # Map the entire support point by point before reading off its quadratic.
    # Byte tables implement a point permutation without constructing an affine
    # action on the coefficient quotient.
    maps = []
    for matrix in certificate['generators']:
        cols = [(matrix>>(r*j))%(1<<r) for j in range(r)]
        perm = [0]
        for c in cols:
            perm += [v^c for v in perm]
        assert len(set(perm))==n
        maps.append([[sum(1<<perm[j+i] for i in range(8) if b&(1<<i)) for b in range(256)]
                     for j in range(0,n,8)])
    atoms = {}
    recorded = set()
    sizes = {}
    attained = 0
    for row in certificate['representatives']:
        rep = row['representative']
        assert rep not in recorded
        seen = {rep}
        stack = [rep]
        while stack:
            code = stack.pop()
            bs = full_truths[code].to_bytes(n//8,'little')
            for move in maps:
                image = sum(table[b] for table,b in zip(move,bs))
                vector = coefficients(image)
                if code==rep:
                    difference = image^cubic
                    constant = difference&1
                    low = [a for a in axes if ((difference>>a)&1)^constant]
                    low += [pairs[j] for j in range(len(pairs)) if vector&(1<<j)]
                    assert difference==truth(([0] if constant else [])+low)
                for pivot in pivots:
                    if vector & (1<<pivot):
                        vector ^= derivatives[pivot]
                nxt = sum(((vector>>p)&1)<<i for i,p in enumerate(free))
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        assert not recorded.intersection(seen)
        recorded.update(seen)
        sizes[rep] = len(seen)
        # Direct character sums independently verify each exact LP witness.
        sign = 1<<(len(axes)+len(pairs))
        weights = [(a,int(w)) for a,w in row['atoms']]
        denom = int(row['denominator'])
        assert denom>0 and all(0<=a<2*sign and w>0 for a,w in weights)
        assert sum(w for _,w in weights)<=certificate['bias_sum']*denom
        protected = {a%sign for a,_ in weights}
        assert set([0]+axes)<=protected
        for atom,_ in weights:
            if atom not in atoms:
                terms = [v for j,v in enumerate(axes+pairs) if atom&(1<<j)]
                atoms[atom] = truth(([0] if atom&sign else [])+terms)
        for t in range(n):
            walsh = sum((-1)**(((x&t).bit_count()+(full_truths[rep]>>x))%2) for x in range(n))
            mixture = sum((-w if (atoms[a]>>t)&1 else w) for a,w in weights)
            assert mixture==walsh*denom
            attained = max(attained,abs(walsh))
    assert len(recorded)==len(full_truths) and attained==certificate['bias_sum']
    return dict(quotient_sizes=sizes,direct_support_moves=len(recorded)*len(maps),
                integer_identities=len(sizes)*n,distinct_signed_quadratics=len(atoms))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('certificate',type=Path)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    args.destination.write_text(json.dumps(audit(json.loads(args.certificate.read_bytes())),
                                          sort_keys=True,indent=2)+'\n')
