"""Cyclic run lengths visible in the leading layer of a depth-one marked trace."""
from collections import defaultdict

from .cnf_cubic_marked_decoder import SeedProbe
from .cnf_cubic_pair_mark_decoder import PairMarkOrbits, _pair_slice_band, pair_letters, reverse_complement
from .cnf_cubic_pair_run_lengths import RunInventory, isolated_pair_sums, order_from_interval_row, suffix_from_runs
from .cnf_cubic_tile_algebra import trace_polynomial


def recover_run_inventory(terms, n, work):
    """Read the lowest total-degree layer in (d,q) of a homogeneous marked trace."""
    if type(n) is not int or n < 1 or not terms:
        return None
    least = n+1
    for key, value in terms.items():
        work.charge(6)
        if (not isinstance(key, tuple) or len(key) != 2 or type(value) is not int or not value
                or any(type(i) is not int or i < 0 for i in key) or sum(key) > n):
            return None
        least = min(least, sum(key))
    count = 2*(n-least)
    if count < 2:
        return None
    work.charge(2*n+1)
    poly = [0]*(2*n+1)
    for (i, j), value in terms.items():
        work.charge(2)
        if i+j != least:
            continue
        weight = -value if i % 2 else value
        for k in range(j+1):
            work.charge(5)
            poly[i+2*k] += weight
            weight = weight*(j-k)//(k+1)
    if poly[0] != 1:
        return None
    # Multiply the highest t coefficient by (1-r)^count. Each run of
    # length l now contributes one factor 1-r^l.
    for degree in range(2*least+1, 2*n+1):
        work.charge(degree)
        for j in range(degree, 0, -1):
            poly[j] -= poly[j-1]
    lengths = []
    degree = 2*n
    for length in range(1, 2*n+1):
        work.charge(2)
        if length > degree:
            break
        multiplicity = -poly[length]
        if not 0 <= multiplicity <= min(count-len(lengths), degree//length):
            return None
        for _ in range(multiplicity):
            work.charge(degree+length+1)
            for j in range(length, degree+1):
                poly[j] += poly[j-length]
            if any(poly[degree-length+1:degree+1]):
                return None
            degree -= length
            lengths.append(length)
    odd = tuple(k for k in lengths if k % 2)
    if degree or len(lengths) != count or len(odd) != 2:
        return None
    return RunInventory(odd, tuple(k for k in lengths if k % 2 == 0))


def run_candidates(inventory, work):
    """Stream distinct run orders lexicographically, identifying reverse complements."""
    order = list(inventory.even)
    left, right = inventory.odd
    while True:
        work.charge(4*len(order)+3)
        if left != right or order <= order[::-1]:
            yield (left, *order, right)
        j = len(order)-2
        while j >= 0 and order[j] >= order[j+1]:
            j -= 1
        if j < 0:
            return
        k = len(order)-1
        while order[k] <= order[j]:
            k -= 1
        order[j], order[k] = order[k], order[j]
        order[j+1:] = reversed(order[j+1:])


def _run_trace(runs, powers, work):
    a, b, c, e = 1, 0, 0, 1
    for j, length in enumerate(runs):
        work.charge(8)
        p = powers[length]
        if j % 2:
            a, c = p*a+(p-1)*b, p*c+(p-1)*e
        else:
            a, b, c, e = p*a, (p-1)*a+b, p*c, (p-1)*c+e
    return a+e


def interval_row_from_formal(terms, n, work):
    """Coefficient of tau² at a=(1-r)²(1+tau²), d=-r, q=1+r²."""
    by_power = defaultdict(lambda: defaultdict(int))
    for (i, j), weight in terms.items():
        h = n-i-j
        if h:
            row = by_power[h]
            weight *= -h if i % 2 else h
            for b in range(j+1):
                work.charge(5)
                row[i+2*b] += weight
                weight = weight*(j-b)//(b+1)
    out = defaultdict(int)
    for h, row in by_power.items():
        row = {i: v for i, v in row.items() if v}
        choose = 1
        for j in range(2*h+1):
            work.charge(3*len(row)+4)
            for i, weight in row.items():
                out[i+j] += choose*weight
            choose = -choose*(2*h-j)//(j+1)
    return {i: v for i, v in out.items() if v}


def recover_run_profile(terms, n, work):
    """List all matching orbits from a supplied complete formal coefficient table."""
    inventory = recover_run_inventory(terms, n, work)
    if inventory is None:
        return None
    modulus = 5**(2*n+1)
    targets = tuple(p.formal(terms, 2*n, modulus, work) for p in (SeedProbe(18, 2, 5), SeedProbe(2, -2, 5)))
    lengths = set(inventory.odd+inventory.even)
    work.charge(n.bit_length()+len(inventory.even)+5*len(lengths))
    powers = [{k: base**k for k in lengths} for base in (-2, 2)]
    matches = []
    pairs = isolated_pair_sums(inventory, work)
    if pairs is None:
        candidates = run_candidates(inventory, work)
    else:
        row = interval_row_from_formal(terms, n, work)
        ordered = order_from_interval_row(inventory, pairs, row, work)
        if ordered is None:
            return None
        candidates = (ordered,)
    for runs in candidates:
        if any(_run_trace(runs, values, work) != target for values, target in zip(powers, targets)):
            continue
        work.charge(n+len(runs))
        word = suffix_from_runs(runs)
        generated, _ = trace_polynomial(pair_letters(word), work)
        work.charge(len(generated)+len(terms)+2*n)
        if generated == terms:
            matches.append(min(word, reverse_complement(word)))
    return tuple(sorted(matches)) if matches else None


def formal_from_pair_slice(coefficients, work):
    """Invert the homogeneous physical slice, rejecting coefficients outside its image."""
    parsed = _pair_slice_band(coefficients, work)
    if parsed is None:
        return None
    n, band = parsed
    mass = sum(band)
    if abs(mass) != 4*(n*n-1):
        return None
    sign = -1 if mass > 0 else 1
    choose = [[1]]
    for j in range(1, 2*n+1):
        work.charge(j+1)
        row = choose[-1]
        choose.append([1]+[a+b for a, b in zip(row, row[1:])]+[1])
    # For U=x²+y² and T=xy, x^(2k)+y^(2k) obeys H_k=U H_(k-1)-T² H_(k-2).
    sums = [[2], [1]]
    for k in range(2, 2*n+1):
        work.charge(2*k)
        row = sums[-1]+[0]*(k//2+1-len(sums[-1]))
        for b, value in enumerate(sums[-2], 1):
            row[b] -= value
        sums.append(row)
    in_shores = defaultdict(int)
    for (i, j), weight in coefficients.items():
        work.charge(2)
        if i == j:
            in_shores[0, j] += weight
        elif i > j:
            k = (i-j)//2
            work.charge(5*len(sums[k]))
            for b, value in enumerate(sums[k]):
                in_shores[k-2*b, j+2*b] += weight*value
    # Shift U=1-p. On the slice a=p², d=T², Delta=-4*sign*T.
    shifted = defaultdict(int)
    for (k, t), weight in in_shores.items():
        if weight:
            work.charge(4*(k+1))
            for j, value in enumerate(choose[k]):
                shifted[j, t] += (-weight if j % 2 else weight)*value
    in_delta = {}
    for (p, t), weight in shifted.items():
        work.charge(6)
        if not weight:
            continue
        residual = n-p//2
        i, j = t-residual, 2*residual-t
        if p % 2 or min(i, j) < 0:
            return None
        value, remainder = divmod(weight, (-4*sign)**j)
        if remainder:
            return None
        in_delta[i, j] = value
    # Delta=(q+2d)-a. Two homogeneous binomial shifts cost O(n³) arithmetic.
    intermediate = defaultdict(int)
    for (i, j), weight in in_delta.items():
        work.charge(3*(j+1))
        for k, value in enumerate(choose[j]):
            intermediate[i, k] += (-weight if (j-k) % 2 else weight)*value
    terms = defaultdict(int)
    for (i, k), weight in intermediate.items():
        if weight:
            work.charge(5*(k+1))
            for j, value in enumerate(choose[k]):
                terms[i+k-j, j] += (weight*value) << (k-j)
    return n, sign, {key: v for key, v in terms.items() if v}


def recover_signed_run_profile(coefficients, work):
    observed = formal_from_pair_slice(coefficients, work)
    if observed is None:
        return None
    n, sign, terms = observed
    words = recover_run_profile(terms, n, work)
    return PairMarkOrbits(sign, words) if words is not None else None
