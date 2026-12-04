"""Find sparse cyclic minors and certify them with a shifted Krylov sequence."""
from functools import lru_cache
from math import comb
from pathlib import Path
from random import Random
import platform
import subprocess

from . import cnf_palette_cyclic_profiles as cyclic
from . import cnf_palette_cubic_profiles as cubic


def partition_edits(s, count, seed=47101):
    """Shuffle nonclean axes into balanced blocks, then toggle one coefficient per edit."""
    if count < 0:
        raise ValueError('edit count must be nonnegative')
    k = cubic.mark_lower_bound(s)
    if not k:
        return [], []
    rng = Random(seed+s)
    axes = list(range(2, s-1))
    rng.shuffle(axes)
    supports = [set(axes[i::k]) for i in range(k)]
    edits = []
    for _ in range(count):
        slot, axis = rng.randrange(k), rng.choice(axes)
        supports[slot].symmetric_difference_update((axis,))
        edits.append((slot, axis))
    return [tuple(sorted(row)) for row in supports], edits


def constant_minor(layout, supports):
    """Select actual independent columns and record the full constant-residue deficit."""
    layout.validate_supports(supports)
    pivots, selected = {}, []
    for column, terms in enumerate(layout.columns(supports)):
        word = 0
        for row, _ in terms:
            word ^= 1 << row
        while word:
            pos = word.bit_length()-1
            if pos not in pivots:
                pivots[pos] = word
                selected.append(column)
                break
            word ^= pivots[pos]
        if len(pivots) == len(layout.orbits):
            break
    return selected, len(layout.orbits)-len(pivots)


def multiply(a, b, modulus):
    return cyclic.remainder(cyclic.product(a, b), modulus)


def power(a, exponent, modulus):
    value = 1
    while exponent:
        if exponent & 1:
            value = multiply(value, a, modulus)
        a = multiply(a, a, modulus)
        exponent >>= 1
    return value


def irreducible(poly):
    degree = poly.bit_length()-1
    x = cyclic.remainder(2, poly)
    value = x
    for i in range(1, degree+1):
        value = multiply(value, value, poly)
        if i <= degree//2 and cyclic.gcd(value^x, poly) != 1:
            return False
    return value == x


def evaluate(poly, powers):
    return cyclic.apply_polynomial(poly, powers)


@lru_cache(maxsize=64)
def residue_field(s, factor):
    """Use a low-tail model of the same field and explicitly check the root embedding."""
    degree = factor.bit_length()-1
    if not 1 <= degree <= 126:
        raise ValueError('native packed fields support degrees 1 through 126')
    if not irreducible(factor) or cyclic.remainder((1 << s)|1, factor):
        raise ValueError('expected an irreducible factor of the rotation polynomial')
    order = next(i for i in range(1, s+1) if not cyclic.remainder(1 | (1 << i), factor))
    tail_bits = min(degree, 64, 128-degree)
    modulus = next(((1 << degree)|tail for tail in range(1, min(1 << tail_bits, 2*s*s+1), 2)
                    if irreducible((1 << degree)|tail)), None)
    if modulus is None:
        raise MinorMiss('field-modulus search budget exhausted')
    exponent = ((1 << degree)-1)//order
    for candidate in range(1, min(1 << degree, s*s+1)):
        generator = power(candidate, exponent, modulus)
        root = 1
        for _ in range(order):
            powers = [1]
            for _ in range(degree):
                powers.append(multiply(powers[-1], root, modulus))
            if evaluate(factor, powers) == 0:
                return modulus, root
            root = multiply(root, generator, modulus)
            if root == 1:
                break
    raise MinorMiss('field-embedding search budget exhausted')


def build_native(directory, compiler='c++'):
    exe = Path(directory)/'cyclic-krylov'
    source = Path(__file__).with_name('cnf_palette_cyclic_krylov.cpp')
    flags = ['-march=native'] if platform.machine().lower() in ('x86_64', 'amd64') else []
    subprocess.run([compiler, '-O3', '-std=c++17', *flags, str(source), '-o', str(exe)], check=True)
    return exe


def minor_rows(layout, supports, selected):
    if any(p != layout.s for _, _, p, _ in layout.orbits):
        raise ValueError('the common minor requires full-period target orbits')
    if len(selected) != len(layout.orbits) or len(set(selected)) != len(selected):
        raise MinorMiss('the selected columns do not form a square minor')
    rows = [[] for _ in layout.orbits]
    slots = {source: i for i, source in enumerate(selected)}
    for index, terms in enumerate(layout.columns(supports)):
        if index in slots:
            for row, shift in terms:
                rows[row].append((slots[index], shift))
    return rows


def probe(executable, rows, s, factor, rhs, seed=47300, *, recurrence=None):
    """Return a verified minor solve when the scalar sequence certifies full rank.

    The rhs and result are polynomial representatives in the low-tail residue field.
    A short recurrence is inconclusive. The sequence starts in the matrix image.
    """
    n = len(rows)
    if len(rhs) != n or not n:
        raise ValueError('expected a nonempty square minor and a matching target')
    degree = factor.bit_length()-1
    modulus, root = residue_field(s, factor)
    size = 1 << degree
    if any(v < 0 or v >= size for v in rhs):
        raise ValueError('noncanonical residue target')
    rng = Random(seed+s+factor)
    perm = list(range(n))
    rng.shuffle(perm)
    scales = [rng.randrange(1, size) for _ in rows]
    def limbs(value):
        return f'{value >> 64} {value & ((1 << 64)-1)}'
    data = [f'{n} {s} {degree} {modulus^size} {int(recurrence is not None)}', limbs(root)]
    for k, i in enumerate(perm):
        data.append(' '.join([limbs(scales[k]), limbs(rng.randrange(size)), limbs(rng.randrange(size)),
                              limbs(multiply(scales[k], rhs[i], modulus)), str(len(rows[i]))]
                             + [f'{j} {shift}' for j, shift in rows[i]]))
    if recurrence is not None:
        if len(recurrence) != n+1:
            raise ValueError('cached recurrence has the wrong degree')
        data.extend(map(limbs, recurrence))
    run = subprocess.run([str(executable)], input='\n'.join(data)+'\n', text=True,
                         stdout=subprocess.PIPE, check=True)
    lines = iter(run.stdout.splitlines())
    dimension, complexity = map(int, next(lines).split())
    if dimension != n or not 0 <= complexity <= n:
        raise ValueError('invalid native certificate header')
    def read_value():
        hi, lo = map(int, next(lines).split())
        value = (hi << 64)|lo
        if not 0 <= value < size:
            raise ValueError('invalid native residue')
        return value
    recurrence = [read_value() for _ in range(complexity+1)]
    solution = None
    if complexity == n and recurrence[-1]:
        solution = [read_value() for _ in range(n)]
        powers = [1]
        for _ in range(1, s):
            powers.append(multiply(powers[-1], root, modulus))
        for i, row in enumerate(rows):
            value = 0
            for j, shift in row:
                value ^= multiply(solution[j], powers[shift], modulus)
            if value != rhs[i]:
                raise AssertionError('physical minor failed its independent field check')
    if next(lines, None) is not None:
        raise ValueError('unexpected native certificate data')
    return dict(modulus=modulus, root=root, complexity=complexity, recurrence=recurrence, solution=solution)


def binary_basis(columns):
    pivots = {}
    for j, value in enumerate(columns):
        tag = 1 << j
        while value:
            i = value.bit_length()-1
            if i not in pivots:
                pivots[i] = value, tag
                break
            v, w = pivots[i]
            value ^= v
            tag ^= w
    return pivots


def coordinates(value, pivots):
    tag = 0
    while value:
        v, w = pivots[value.bit_length()-1]
        value ^= v
        tag ^= w
    return tag


def normal_basis(s, bases, mul):
    """Build a cyclic Frobenius vector by choosing a generator on each primary component."""
    theta = 0
    for f in cyclic.rotation_factors(s):
        test = cyclic.quotient((1 << s)|1, f)
        projector = cyclic.primary_projector(s, f)
        for i in range(s):
            powers = [row[i] for row in bases]
            if evaluate(test, powers):
                theta ^= evaluate(projector, powers)
                break
        else:
            raise AssertionError('supplied field has a deficient Frobenius minimal polynomial')
    columns = cyclic.conjugate_values(theta, s, mul)
    pivots = binary_basis(columns)
    if len(pivots) != s:
        raise AssertionError('primary generators did not yield a normal basis')
    return columns, pivots


def rotate(word, shift, s):
    return ((word << shift) & ((1 << s)-1)) | (word >> (s-shift))


class MinorMiss(ValueError):
    """This common-minor certificate did not succeed."""


class MinorChart:
    """Reuse a certified sparse minor, including primary corrections at repeated roots."""
    @classmethod
    def from_echelon(cls, ordered, s, mul, unit, executable, field_coordinates):
        # The unique reduced basis descends to F2 even when the input rows
        # are arbitrary K-linear mixtures of the original binary marks.
        if s%3 == 0 or any(c != unit for row, _ in ordered for c in row.values()):
            return None
        if any(f.bit_length()-1 > 126 for f in cyclic.rotation_factors(s)):
            return None
        try:
            return cls(s, [sorted(row) for row, _ in ordered], mul, executable,
                       field_coordinates=field_coordinates)
        except MinorMiss:
            return None

    def __init__(self, s, supports, mul, executable, *, field_coordinates=None):
        self.s = s
        self.mul = mul
        self.executable = str(executable)
        self.supports = tuple(tuple(row) for row in supports)
        layout = cyclic.OrbitLayout(s)
        self.selected, deficit = constant_minor(layout, self.supports)
        if deficit:
            if s%2 == 0:
                raise MinorMiss(f'repeated constant residue misses {deficit} rows')
            from .cnf_palette_block_relations import ExteriorColumns, selected_columns
            k, n = len(self.supports), s-3
            if k*n-k*(k+1)//2 != len(layout.orbits):
                raise MinorMiss('the deficient library has no exactly tight exterior minor')
            try:
                self.selected = selected_columns(ExteriorColumns(s,self.supports,layout))
            except ValueError as exc:
                raise MinorMiss('the marks do not span the tight exterior minor') from exc
        self.rows = minor_rows(layout, self.supports, self.selected)
        if not self.rows:
            raise MinorMiss('the clean chart alone is sufficient')
        self.layout = cyclic.OrbitLayout(s, include_clean=True)
        self.nonclean = [i for i, row in enumerate(self.layout.orbits) if not row[3]]
        binary_columns = [0]*len(self.rows)
        for i, row in enumerate(self.rows):
            for j, _ in row:
                binary_columns[j] ^= 1 << i
        self.binary = binary_basis(binary_columns)
        self.certificates = {}
        rng = Random(47511+s)
        for f in cyclic.rotation_factors(s):
            if f == 3:
                continue
            size = 1 << (f.bit_length()-1)
            rhs = [rng.randrange(size) for _ in self.rows]
            cert = probe(executable, self.rows, s, f, rhs)
            if cert['solution'] is None:
                raise MinorMiss(f'scalar recurrence at {f:#x} did not certify the selected minor')
            self.certificates[f] = cert['recurrence']
        if field_coordinates is None:
            from .cnf_palette_binomial_profiles import trace_coordinates
            unit = cubic.field_unit(s, mul)
            self.bases = cubic.frobenius_basis(s, mul)
            self.trace_mask, self.conjugates = trace_coordinates(s, mul, unit)
        else:
            self.bases, self.trace_mask, self.conjugates = field_coordinates
        self.normal, self.normal_coordinates = normal_basis(s, self.bases, mul)
        maps = []
        for support in self.supports:
            images = [0]*s
            for d in support:
                for i, value in enumerate(self.bases[d]):
                    images[i] ^= value
            maps.append(tuple(images))
        self.profiles = tuple(maps)
        self.codimension = deficit
        self.rank = sum(comb(s, d) for d in range(4))-deficit
        self.free_rows = [j for j in range(len(self.rows)) if j not in self.binary]

    def _binary_syndrome(self,word):
        for j in range(len(self.rows)-1,-1,-1):
            if (word >> j)&1 and j in self.binary:
                word ^= self.binary[j][0]
        return sum(((word >> j)&1) << i for i,j in enumerate(self.free_rows))

    def _multiply_minor(self, values):
        result = []
        for row in self.rows:
            word = 0
            for j, shift in row:
                word ^= rotate(values[j], shift, self.s)
            result.append(word)
        return result

    def solve_words(self, rhs):
        """Return normal-basis slopes, or None for an incompatible proper-image target."""
        s, n = self.s, len(self.rows)
        if len(rhs) != n or any(v < 0 or v.bit_length()>s for v in rhs):
            raise ValueError('invalid cyclic target')
        if self.codimension and self._binary_syndrome(sum((v.bit_count()%2) << i for i,v in enumerate(rhs))):
            return None
        slopes = [0]*n
        for f in cyclic.rotation_factors(s):
            degree = f.bit_length()-1
            if f != 3:
                modulus, root = residue_field(s, f)
                powers = [1]
                for _ in range(1, degree):
                    powers.append(multiply(powers[-1], root, modulus))
                back = binary_basis(powers)
            component = [0]*n
            residual = list(rhs)
            divisor = 1
            for _ in range(s & -s):
                reduced = [cyclic.remainder(cyclic.quotient(v, divisor), f) for v in residual]
                if any(reduced):
                    if f == 3:
                        tag = coordinates(sum(v << i for i, v in enumerate(reduced)), self.binary)
                        delta = [(tag >> i)&1 for i in range(n)]
                    else:
                        target = [evaluate(v, powers) for v in reduced]
                        result = probe(self.executable, self.rows, s, f, target, recurrence=self.certificates[f])
                        delta = [coordinates(v, back) for v in result['solution']]
                    for i, v in enumerate(delta):
                        component[i] ^= cyclic.product(divisor, v)
                    residual = [a^b for a, b in zip(rhs, self._multiply_minor(component))]
                divisor = cyclic.product(divisor, f)
            if any(cyclic.remainder(v, divisor) for v in residual):
                raise AssertionError('primary lift failed')
            projector = cyclic.primary_projector(s, f)
            for i, v in enumerate(component):
                slopes[i] ^= cyclic.remainder(cyclic.product(v, projector), (1 << s)|1)
        if self._multiply_minor(slopes) != list(rhs):
            raise AssertionError('cyclic minor witness failed exact reconstruction')
        return slopes

    def syndrome(self, terms):
        terms = tuple(terms)
        if any(t < 0 or t.bit_length()>self.s or t.bit_count()>3 for t in terms):
            raise ValueError('expected cubic ANF in the supplied selector coordinates')
        if self.codimension:
            target,_ = cubic.cubic_spectrum(terms,self.s,self.mul,self.conjugates,self.layout.orbits)
            trace = sum(((target[r]&self.trace_mask).bit_count()%2) << i for i,r in enumerate(self.nonclean))
            return self._binary_syndrome(trace)
        return 0

    def solve(self, terms):
        s = self.s
        target, low = cubic.cubic_spectrum(terms, s, self.mul, self.conjugates, self.layout.orbits)
        residual = [coordinates(v, self.normal_coordinates) for v in target]
        words = self.solve_words([residual[i] for i in self.nonclean])
        if words is None:
            return None
        right = [[0]*s for _ in range(len(self.supports)+1)]
        def add_slope(slot, j, word):
            c = evaluate(word, self.normal)
            if c:
                for i, basis in enumerate(self.bases[j]):
                    right[slot][i] ^= self.mul(c, basis)
        for col, word in zip(self.selected, words):
            slot, offset = divmod(col, s-3)
            j = offset+2
            add_slope(slot, j, word)
            for d in self.supports[slot]:
                term = self.layout.at[d][j]
                if term is not None:
                    i, shift = term
                    residual[i] ^= rotate(word, shift, s)
        for j in self.layout.indices:
            term = self.layout.at[1][j]
            if term is not None:
                i, shift = term
                add_slope(-1, j, rotate(residual[i], (-shift)%s, s))
                residual[i] = 0
        if any(residual):
            raise AssertionError('spare failed to absorb the clean orbit residual')
        selector = cubic.match_selector(low, self.bases[0], self.profiles+(self.bases[1],),
                                        right, self.trace_mask, self.mul)
        return dict(selector_terms=selector, right_slopes=right)


def first_block_repairs(s, *, seed=47101):
    """Test every single toggle in block zero after eliminating the common prefix once."""
    layout = cyclic.OrbitLayout(s)
    parts, _ = partition_edits(s, 0, seed=seed)
    if not parts:
        raise ValueError('at least one prescribed mark is required')
    prefix = {}
    xors = 0
    for terms in layout.columns(parts[1:]):
        value = 0
        for row, _ in terms:
            value ^= 1 << row
        while value:
            pivot = value.bit_length()-1
            if pivot not in prefix:
                prefix[pivot] = value
                break
            value ^= prefix[pivot]
            xors += 1
    # In ascending order, substitute each pivot row into the already
    # projected smaller coordinates. Free coordinates get distinct unit bits.
    projections = []
    remaining = 0
    for i in range(len(layout.orbits)):
        if i in prefix:
            value = evaluate(prefix[i] ^ (1 << i), projections)
        else:
            value = 1 << remaining
            remaining += 1
        projections.append(value)
    def columns(support):
        values = []
        for terms in layout.columns([support]):
            word = 0
            for row, _ in terms:
                word ^= projections[row]
            values.append(word)
        return values
    original = columns(parts[0])
    deficits = {}
    for h in layout.indices:
        altered = [a^b for a, b in zip(original, columns([h]))]
        deficits[h] = remaining-len(binary_basis(altered))
    return dict(prefix_rank=len(prefix), prefix_reductions=xors, quotient_rows=remaining,
                unedited_deficit=remaining-len(binary_basis(original)), deficits=deficits)
