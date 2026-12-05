"""Finite exact recurrence certificate for every pair of fivefold orientation levels."""
from argparse import ArgumentParser
from functools import cache
from itertools import product
import json
from pathlib import Path


def generators(coarse):
    common = {'': 1}
    for letter in coarse:
        added = {w+letter: v for w, v in common.items()}
        for w, v in added.items():
            common[w] = common.get(w, 0)+v
    images = {}
    for letter in 'xym':
        col = dict(common)
        del col['']
        for w, v in common.items():
            col[letter+w] = col.get(letter+w, 0)+v
        images[letter] = col
    return images


def columns(bound, minimum, difference=False):
    maps = [generators('xyyx'), generators('yxxy')]
    @cache
    def image(word, budget, sign):
        if not word:
            return {'':1}
        out = {}
        for prefix, coefficient in maps[sign][word[0]].items():
            if len(prefix)+len(word)-1 > budget:
                continue
            for suffix, value in image(word[1:], budget-len(prefix), sign).items():
                key = prefix+suffix
                out[key] = out.get(key, 0)+coefficient*value
        return out
    result = {}
    for length in range(minimum, bound+1):
        for head in 'xym':
            for tail in product('xy', repeat=length-1):
                word = head+''.join(tail)
                col = image(word, bound, 0).copy()
                if difference:
                    for key, v in image(word, bound, 1).items():
                        col[key] = col.get(key, 0)-v
                result[word] = [(w, v) for w, v in col.items() if v]
    image.cache_clear()
    return result


def apply(columns, vector):
    out = {}
    for word, value in vector.items():
        for key, factor in columns[word]:
            out[key] = out.get(key, 0)+factor*value
    return {k:v for k, v in out.items() if v}


def multiply(left, right, mask):
    a, b, c, d = left
    e, f, g, h = right
    return tuple(v & mask for v in (a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h))


def trace_functional(words):
    # Evaluate [u**8 tau**4] at u=B**9, tau=B. Through u-degree
    # eight, tau-degree never exceeds eight. At most sixteen original
    # microletters occur, so their coefficient heights are below B.
    bits = 64
    tau = 1 << bits
    u = tau**9
    shift = bits*(8*9+4)
    mask = (1 << (shift+bits))-1
    p, q = (1+u, u*tau, 0, 1), (1+u, 0, u*tau, 1)
    macros = {}
    for letter, left, right in [('x', p, p), ('y', q, q), ('m', q, p)]:
        a, b, c, d = multiply(left, right, mask)
        macros[letter] = (a-1, b, c, d-1)
    out = {}
    for word in words:
        m = (1, 0, 0, 1)
        for letter in word:
            m = multiply(m, macros[letter], mask)
        out[word] = ((m[0]+m[3]) & mask) >> shift
    return out


def verify_reference():
    from .cnf_cubic_cross_components import Work
    from .cnf_cubic_fivefold_moment import lift_chart, moment_chart, reference_moment

    # Grades 1 through 8 give exponents 5**j with multiplicity at most
    # the number of these grades >= j. Both reference formulas satisfy
    # the resulting monic recurrence of order 44.
    order = sum(length+1 for length in range(1, 9))
    shift, mask, matrices = moment_chart(5**(order-1))
    for depth in range(order):
        mark = matrices[0]
        exact = ((mark[0]+mark[3]) & mask) >> shift
        assert reference_moment(depth, 5**depth) == exact
        matrices = lift_chart(matrices, 1, mask, Work(None))
    return order


def verify_separator_identity():
    """Interpolate the first three even trace coefficients at independent r, x, y, f, g."""
    radix = 1 << 80
    mask = radix**5-1
    checked = 0
    for r in range(11):
        p = (r, radix, 0, 1)
        q = (r, 0, radix, 1)
        blocks = [multiply(a, b, mask) for a, b in ((q, p), (p, p), (q, q))]
        for x, y, f, g in product(range(6), repeat=4):
            fine = (x, radix*f, radix*g, y)
            mark, upper, lower = [multiply(block, fine, mask) for block in blocks]
            values = []
            for a, b in ((upper, lower), (lower, upper)):
                mat = mark
                for block in (a, b, b, a):
                    mat = multiply(mat, block, mask)
                values.append((mat[0]+mat[3]) & mask)
            bracket = ((f+g)*r*(r-1)*(r*r*x+y)
                       + (r*r*x-y)**2 - 2*r*y*(x-y))
            expected = r*x*y*(r+1)*(f-g)*bracket
            assert values[0]-values[1] == expected*radix**4
            checked += 1
    return checked


def verify():
    # A fixed orientation acts on each length-l graded quotient by a
    # diagonalizable operator with eigenvalues among 1,5,...,5**l.
    # Multiplying the annihilators across retained grades bounds each
    # one-gap recurrence. Each difference raises the minimum grade by two.
    c_terms = sum(l+1 for l in range(1, 5))
    b_terms = sum(l+1 for l in range(3, 7))
    a_terms = sum(l+1 for l in range(5, 9))
    small = columns(4, 1)
    first_difference = columns(6, 1, True)
    middle = columns(6, 3)
    second_difference = columns(8, 3, True)
    large = columns(8, 5)
    assert all(len(k)>=len(w)+2 for cols in (first_difference, second_difference)
               for w, col in cols.items() for k, v in col)
    functional = trace_functional(large)
    left_rows = [functional]
    for _ in range(1, a_terms):
        previous = left_rows[-1]
        left_rows.append({w:sum(v*previous[k] for k, v in col) for w, col in large.items()})
    start = {'m':1}
    checked = 0
    for c in range(c_terms):
        vector = apply(first_difference, start)
        for b in range(b_terms):
            twice = apply(second_difference, vector)
            for a, row in enumerate(left_rows):
                expected = 4*(3200*625**a*125**b*25**c*(1-8*c)-320*125**a*25**b*5**c)
                assert sum(row[k]*v for k, v in twice.items()) == expected, (a, b, c)
                checked += 1
            vector = apply(middle, vector)
        start = apply(small, start)
    return dict(gap_recurrence_orders=[a_terms, b_terms, c_terms], exact_checks=checked,
                large_basis=len(large), middle_basis=len(middle), small_basis=len(small),
                separator_polynomial_checks=verify_separator_identity(),
                reference_recurrence_checks=verify_reference())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    path=parser.parse_args().output
    result=verify()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+'\n')
