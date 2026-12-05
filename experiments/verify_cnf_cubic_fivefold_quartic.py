"""Certify fivefold quartic differences and the depths at which root residues can meet."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
import json
from math import gcd
from pathlib import Path

from .cnf_cubic_cross_components import Work
from .cnf_cubic_fivefold_quartic import (
    child, child_blocks, fine_matrix, recover_orientations, residue, residue_coefficients,
)
from .cnf_cubic_pair_mark_decoder import reverse_complement
from .cnf_cubic_pair_run_lengths import marked_runs
from .cnf_cubic_pair_trace_rows import quartic_at_two
from .measure_cnf_cubic_pair_interleavings import interleave
from .measure_cnf_cubic_fivefold_moment import ambiguous_roots


def separator_certificate():
    # m is degree at most five in each entry of F. pq is degree at most ten.
    # At t=1 the largest nonnegative coefficient is <=3**20 * 20**10
    # times four from the two traces, below a digit in this radix.
    radix = 1 << 96
    mask = radix**5-1

    def times(left, right):
        a, b, c, d = left
        e, f, g, h = right
        return tuple(v & mask for v in (a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h))

    mark = (4, 2*radix, 2*radix, 1+radix**2)
    upper = (4, 3*radix, 0, 1)
    lower = (4, 0, 3*radix, 1)
    checked = 0
    for x, y, f, g in product(range(11), repeat=4):
        fine = (x, radix*f, radix*g, y)
        values = []
        for a, b in ((upper, lower), (lower, upper)):
            matrix = fine
            for block in (a, b, b, a):
                matrix = times(times(matrix, block), fine)
            traces = []
            for block in (mark, upper, lower):
                entries = times(block, matrix)
                traces.append((entries[0]+entries[3]) & mask)
            m, p, q = traces
            values.append((m, (p*q) & mask))
        marked = 6*x*y*(f-g)*((f+g)*(8*x+2*y)+16*x*x-12*x*y+5*y*y)
        paired = -216*x*x*y*y*(f-g)*(4*x-y)**2*(4*x+y)*(16*x*x+y*y)
        assert values[0][0]-values[1][0] == radix**4*marked
        assert values[0][1]-values[1][1] == radix**4*paired
        checked += 1
    return dict(variable_degree_bound=10, values_per_variable=11, exact_grid_points=checked)


def possible_depths(left, right, width):
    """Solve the necessary residue equality for the number of remaining lifts.

    Return (period exponent, residue) for one class modulo a power of two,
    or None when no nonnegative depth can meet the condition.
    """
    modulus = 1 << width
    a, b, c = [(x-y) % modulus for x, y in zip(left, right)]
    assert c == 0  # common band gives the same linear coefficient of pq
    divisor = gcd(2*b, modulus)
    if a % divisor:
        return None
    period = modulus//divisor
    if period == 1:
        return (0, 0)
    # h=(5**d-1)/2 is even. Solve for h/2, then take the base-five log.
    h_over_two = (-(a//divisor)*pow(2*b//divisor, -1, period)) % period
    target = 1+4*h_over_two
    bits = period.bit_length()-1
    mask = 4*period-1
    power, accumulated, depth = 5, 1, 0
    for j in range(bits):
        if (accumulated ^ target) & (1 << (j+2)):
            depth += 1 << j
            accumulated = accumulated*power & mask
        power = power*power & mask
    assert accumulated == target and pow(5, depth, mask+1) == target
    return bits, depth


def common_depth(left, right):
    if left is None or right is None:
        return None
    if left[0] > right[0]:
        left, right = right, left
    return right if (right[1]-left[1]) % (1 << left[0]) == 0 else None


def inspect_pair(first, second, width, refinement, work):
    live = [(first, second, (0, 0), '', '')]
    minimum = []
    surviving = []
    witness = None
    for level in range(refinement+1):
        next_level = []
        earliest = None
        compatible = 0
        for a, b, old, path_a, path_b in live:
            condition = possible_depths(residue_coefficients(a, width, work),
                                        residue_coefficients(b, width, work), width)
            if condition is not None:
                bits, relative = condition
                condition = bits, (level+relative) % (1 << bits)
            condition = common_depth(old, condition)
            if condition is None:
                continue
            compatible += 1
            bits, start = condition
            period = 1 << bits
            lower = max(1, level)
            first_depth = lower+(start-lower) % period
            if earliest is None or first_depth < earliest:
                earliest = first_depth
                if level == refinement:
                    witness = dict(paths=[path_a, path_b], residue=str(start), period_exponent=bits)
            if level < refinement:
                a_blocks, b_blocks = child_blocks(a, work), child_blocks(b, work)
                a_children = [child(a, a_blocks, s, work) for s in (1, -1)]
                b_children = [child(b, b_blocks, s, work) for s in (1, -1)]
                for i, j in product(range(2), repeat=2):
                    next_level.append((a_children[i], b_children[j], condition, path_a+str(i), path_b+str(j)))
        minimum.append(earliest)
        surviving.append(compatible)
        live = next_level
        width = 5*width+8
    return minimum, surviving, witness


def check_flat_lifts(group, mats, work):
    """Independently evaluate literal words before extrapolating in depth."""
    checked = 0
    for depth in (1, 2):
        seen = set()
        for word, matrix in zip(group, mats):
            width = 2*len(word)
            expected = residue(residue_coefficients(matrix, width, work), (5**depth-1)//2, width)
            for signs in product((1, -1), repeat=depth):
                if signs[0] < 0 and word == reverse_complement(word):
                    continue
                actual = word
                for sign in signs:
                    bit = int(sign < 0)
                    actual = interleave(actual, (bit, 1-bit, 1-bit, bit))
                scalar = quartic_at_two(marked_runs(actual), work)
                assert scalar & ((1 << width)-1) == expected
                assert recover_orientations(word, depth, scalar, work) == signs
                assert scalar not in seen
                seen.add(scalar)
                checked += 1
    return checked


def census(refinement=2):
    rows = []
    surviving = Counter()
    earliest = [None]*(refinement+1)
    permanent = candidates = flat_checks = 0
    for group in ambiguous_roots():
        pair_records = []
        work = Work(None)
        mats = [fine_matrix(w, work) for w in group]
        flat_checks += check_flat_lifts(group, mats, work)
        for i, j in combinations(range(len(group)), 2):
            bounds, counts, witness = inspect_pair(mats[i], mats[j], 2*len(group[0]), refinement, work)
            pair_records.append(dict(indices=[i, j], first_possible_depth=[
                None if v is None else str(v) for v in bounds], prefix_pairs=counts,
                earliest_final_class=witness))
            if all(v is None or v >= refinement for v in bounds[:-1]) and bounds[-1] is None:
                permanent += 1
            candidates += 1
            for k, (v, count) in enumerate(zip(bounds, counts)):
                surviving[k] += count
                if v is not None and (earliest[k] is None or v < earliest[k]):
                    earliest[k] = v
        rows.append(dict(root_words=[''.join(map(str, w)) for w in group], pairs=pair_records))
    return dict(root_bands=len(rows), root_orbit_pairs=candidates, separated_at_every_depth=permanent,
                flat_lifts_checked=flat_checks,
                refinement=refinement, compatible_prefix_pairs=[surviving[i] for i in range(refinement+1)],
                earliest_necessary_depth=[str(v) if v is not None else None for v in earliest],
                root_certificates=rows)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path = parser.parse_args().output
    result = dict(identity=separator_certificate(), census=census())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')
