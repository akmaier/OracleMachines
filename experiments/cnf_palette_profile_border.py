"""Fit one extra Frobenius profile in the exact obstruction space of a binomial forest."""
from . import cnf_palette_cubic_profiles as cubic
from .cnf_palette_binomial_profiles import _scaled_add


def one_residual_basis(pivots, s, mul, unit):
    """Recover every weight-one/two direction, then a minimum-support representative of the last coset."""
    if len(pivots) < 2:
        return None
    free = [j for j in range(2, s-1) if j not in pivots]
    groups = {}
    locations = {}
    sparse = []
    for j in range(2, s-1):
        # The quotient column of e_j modulo the supplied mark space.
        if j in pivots:
            column = tuple(pivots[j][0].get(i, 0) for i in free)
        else:
            column = tuple(unit if i == j else 0 for i in free)
        scale = next((v for v in column if v), 0)
        if not scale:
            locations[j] = None
            sparse.append({j: unit})
            continue
        inverse = cubic.inverse_field(scale, s, mul, unit)
        key = tuple(mul(v, inverse) for v in column)
        if key in groups:
            rep, rep_inverse = groups[key]
            ratio = mul(scale, rep_inverse)
            locations[j] = rep, ratio
            sparse.append({j: unit, rep: ratio})
        else:
            groups[key] = j, inverse
            locations[j] = j, unit
    if not sparse or len(sparse) != len(pivots)-1:
        return None
    # Folding onto one representative per projective class minimizes the
    # number of occupied coordinates in this one-dimensional quotient.
    for row, _ in pivots.values():
        folded = {}
        for j, value in row.items():
            pos = locations[j]
            if pos is not None:
                rep, ratio = pos
                folded[rep] = folded.get(rep, 0) ^ mul(value, ratio)
        folded = {j: v for j, v in folded.items() if v}
        if folded:
            break
    else:
        raise AssertionError('missing final quotient direction')
    result = []
    for row in sparse+[folded]:
        tag = {}
        for j, value in row.items():
            if j in pivots:
                _scaled_add(tag, pivots[j][1], value, mul)
        result.append((row, tag))
    return result


def _selected_bits(value, bits):
    return sum(((value >> bit) & 1) << i for i, bit in enumerate(bits))


class BorderedChart:
    """Store binary pivots only for the additional mark after contraction of the graph."""

    def __init__(self, base, extra, spec):
        self.base = base
        self.mul = base.mul
        self.s = s = base.s
        self.bases = base.bases
        self.trace_mask = base.trace_mask
        self.profiles = base.profiles + (tuple(extra),)
        self.spec = tuple(spec)
        projections = base._projections_for_syndrome()
        projection_index = {component: pos for pos, (component, _) in enumerate(projections)}
        self.pivots = {}
        self.row_xors = 0
        # The same physical Frobenius contributions lift a fitted border slope
        # back onto all cubic rows, including the already anchored components.
        self.contributions = [[] for _ in range(s)]
        coeffs = self.spec
        for r in range(s):
            for j in range(1, s):
                for d, value in coeffs:
                    if d and d != j:
                        triple = tuple(sorted((r, (r+d) % s, (r+j) % s)))
                        self.contributions[j].append((r, base.index[triple], value))
            coeffs = [(d, base._multiply(v, v)) for d, v in coeffs]
        for j, terms in enumerate(self.contributions):
            forms = [{} for _ in projections]
            for r, idx, value in terms:
                which = projection_index.get(base.owner[idx])
                if which is not None:
                    form = forms[which]
                    form[r] = form.get(r, 0) ^ base._multiply(value, base.weights[idx])
            for i in range(s):
                word = offset = 0
                for form, (_, bits) in zip(forms, projections):
                    value = 0
                    for r, scalar in form.items():
                        value ^= base._multiply(scalar, self.bases[r][i])
                    word |= _selected_bits(value, bits) << offset
                    offset += len(bits)
                tag = 1 << (j*s+i)
                while word:
                    pivot = word.bit_length()-1
                    if pivot not in self.pivots:
                        self.pivots[pivot] = word, tag
                        break
                    v, w = self.pivots[pivot]
                    word ^= v
                    tag ^= w
                    self.row_xors += 1
        self.order = sorted(self.pivots, reverse=True)
        self.free = [i for i in range(base.codimension) if i not in self.pivots]
        self.codimension = len(self.free)
        self.rank = base.rank+len(self.pivots)

    def _reduce(self, word):
        tag = 0
        for i in self.order:
            if word & (1 << i):
                v, w = self.pivots[i]
                word ^= v
                tag ^= w
        return _selected_bits(word, self.free), tag

    def syndrome(self, terms):
        return self._reduce(self.base.syndrome(terms))[0]

    def solve(self, terms):
        base, s = self.base, self.s
        rhs, low = base._spectrum(terms)
        missing, tag = self._reduce(base._pack_rhs(rhs))
        if missing:
            return None
        mask = (1 << s)-1
        extra_right = [0]*s
        for j, terms_j in enumerate(self.contributions):
            c = (tag >> (j*s)) & mask
            if not c:
                continue
            for i, x in enumerate(self.bases[j]):
                extra_right[i] ^= base._multiply(c, x)
            powers = [c]
            for _ in range(1, s):
                powers.append(base._multiply(powers[-1], powers[-1]))
            for r, idx, scalar in terms_j:
                rhs[idx] ^= base._multiply(scalar, powers[r])
        lifted = base._lifted_solution(rhs)
        if lifted is None:
            raise AssertionError('the fitted border did not cancel the graph syndrome')
        rows = base._physical_slopes(lifted)
        rows.insert(-1, extra_right)
        factors = self.profiles+(self.bases[1],)
        selector = cubic.match_selector(low, self.bases[0], factors, rows, self.trace_mask, self.mul)
        return dict(selector_terms=selector, right_slopes=rows)
