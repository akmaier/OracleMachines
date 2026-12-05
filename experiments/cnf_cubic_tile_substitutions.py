"""Recover cyclic AB/BA substitutions and compose their trace polynomials."""
from collections import Counter, defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Nesting:
    root: tuple
    offsets: tuple


def recover_nesting(letters, work, max_depth=None):
    """Each valid adjacent pair encodes its first letter. Try both cyclic alignments."""
    offsets = []
    while max_depth is None or len(offsets) < max_depth:
        n = len(letters)
        work.charge(2)
        if not n or n % 2:
            break
        for offset in (0, 1):
            for i in range(offset, n, 2):
                work.charge(2)
                if letters[i] == letters[(i+1) % n]:
                    break
            else:
                work.charge(2+n//2)
                letters = letters[offset::2]
                offsets.append(offset)
                break
        else:
            break
    return Nesting(letters, tuple(offsets))


def lift_trace(terms, length, work):
    """Expand q' in two binomial passes, combining parents with equal i+j first."""
    # A parent term is q^(length-2r) d^(2i) [p²(q-2d)+2d²]^j, r=i+j.
    # After the first pass its remaining factor (q-2d)^ell depends only on ell.
    by_power = defaultdict(list)
    out = Counter()
    work.charge(2*len(terms))
    for (i,j), value in terms.items():
        total = i+j
        # ell=0 is already a single d,q monomial and never needs the second pass.
        work.charge(5)
        out[2*total,length-2*total] += value << j
        if j:
            by_power[j].append((total,value))
    middle = Counter()
    for j, entries in by_power.items():
        weight = j << (j-1)
        for ell in range(1,j+1):
            work.charge(5+3*len(entries))
            for total, value in entries:
                middle[total,ell] += value*weight
            weight = weight*(j-ell)//(2*(ell+1))
        del entries
    first_peak = 2*len(terms)+len(middle)+len(out)
    del by_power
    by_degree = defaultdict(list)
    work.charge(3*len(middle))
    for (total,ell), value in middle.items():
        if value:
            by_degree[ell].append((2*(total-ell),length-2*total+ell,value))
    peak = max(first_peak,len(terms)+2*len(middle)+len(out))
    del middle
    for ell, entries in by_degree.items():
        weight = 1
        for b in range(ell+1):
            work.charge(5+4*len(entries))
            for i,j,value in entries:
                out[i+b,j-b] += value*weight
            weight = -2*weight*(ell-b)//(b+1)
    peak = max(peak,len(terms)+sum(map(len,by_degree.values()))+2*len(out))
    work.charge(len(out))
    return {key:v for key,v in out.items() if v}, peak


def lift_nesting(nesting, terms, peak, work):
    n = len(nesting.root)
    for _ in nesting.offsets:
        terms, slots = lift_trace(terms,n,work)
        peak = max(peak,slots)
        n *= 2
    return terms, peak
