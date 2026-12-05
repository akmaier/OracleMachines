"""Invert a leading marked depth-two tile trace from its signed z=0 slice."""
from dataclasses import dataclass
from math import isqrt

from .cnf_cubic_tile_algebra import trace_polynomial


def _det3(rows):
    (a, b, c), (d, e, f), (g, h, i) = rows
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)


def _precision(length, work):
    # Scaled word matrices have row sum <= 32**length. Lift i²=-1 along with the modulus.
    modulus, imaginary = 97, 22
    bound = 2 << (5*length)
    while modulus <= bound:
        modulus *= modulus
        imaginary = (imaginary-(imaginary*imaginary+1)*pow(2*imaginary, -1, modulus)) % modulus
        work.charge(9)
    return modulus, imaginary


@dataclass(frozen=True)
class SeedProbe:
    square: int
    determinant: int
    mixed: int

    def formal(self, terms, tiles, modulus, work):
        degree = tiles//2
        a, d, q = self.square, self.determinant, self.mixed
        # The input is homogeneous of degree N/2 in (p²,d,q).
        inverse = pow(a, -1, modulus)
        ratios = (d*inverse % modulus, q*inverse % modulus)
        powers = []
        work.charge(7+degree.bit_length()*2)
        for ratio in ratios:
            row = [1]
            for _ in range(degree):
                row.append(row[-1]*ratio % modulus)
            work.charge(2*degree)
            powers.append(row)
        total = sum(v*powers[0][i]*powers[1][j] for (i, j), v in terms.items())
        work.charge(4*len(terms))
        return total*pow(a, degree, modulus) % modulus

    def slice(self, coefficients, tiles, sign, modulus, work):
        a, d, q = self.square, self.determinant, self.mixed
        inverse_delta = pow((q-a+2*d) % modulus, -1, modulus)
        t = -4*sign*d*inverse_delta % modulus
        scale = 16*d*inverse_delta**2 % modulus
        rho = scale*a % modulus
        t2 = t*t % modulus
        powers = [1]
        for _ in range(2*tiles):
            powers.append(powers[-1]*t % modulus)
        # H_r = (x²)^r + (y²)^r. Store the constant part in the extension w²=rho.
        # x²+y²=1-w, xy=t. The promised trace is even in w.
        h = [2, 1]
        old_u, old_v, u, v = 2, 0, 1, -1
        for _ in range(2, tiles+1):
            new_u = (u-rho*v-t2*old_u) % modulus
            new_v = (v-u-t2*old_v) % modulus
            old_u, old_v, u, v = u, v, new_u, new_v
            h.append(u)
        work.charge(16+4*tiles+10*(tiles-1)+2*tiles.bit_length())
        total = 0
        for (i, j), coefficient in coefficients.items():
            work.charge(1)
            if i >= j:
                multiplier = 1 if i == j else h[(i-j)//2]
                total += coefficient*powers[j]*multiplier
                work.charge(4)
        return total*pow(scale, -(tiles//2), modulus) % modulus


class MarkedDecoder:
    """Three calibrated measurements for a depth-two suffix of a fixed length."""
    def __init__(self, length, work):
        if length < 0:
            raise ValueError('suffix length must be nonnegative')
        self.length = length
        self.modulus, imaginary = _precision(length, work)
        m = self.modulus
        quarter = pow(4, -1, m)
        trace = 17*quarter % m
        self.probes = []
        self.rows = []
        self.work = work
        mark = (1, 1, 1, 0)
        x, y = (0, 1, 1, 0), (1, 0, 0, 1)
        calibration = [trace_polynomial(mark+s, work)[0] for s in ((), x, y)]
        for d, q in ((1, 2*pow(3, -1, m)), (1, -2*pow(3, -1, m)), (imaginary, 2*pow(5, -1, m))):
            a = (trace-2*d*d)*pow(q-2*d, -1, m) % m
            probe = SeedProbe(a, d, q%m)
            self.probes.append(probe)
            self.rows.append([probe.formal(poly, n, m, work) for poly, n in zip(calibration, (4, 8, 8))])
        self.inverse_minor = pow(_det3(self.rows), -1, m)
        work.charge(45)

    def decode(self, measurements):
        """Recover a candidate from three residues. The slice recognizer verifies it exactly."""
        if len(measurements) != 3:
            raise ValueError('three marked measurements are required')
        m = self.modulus
        scale = pow(4, self.length, m)*self.inverse_minor % m
        coordinates = []
        for j in range(3):
            rows = [r[:j]+[v%m]+r[j+1:] for r, v in zip(self.rows, measurements)]
            coordinates.append(scale*_det3(rows) % m)
        ident, x, y = coordinates
        quarter = pow(4, -1, m)
        # These three linear forms vanish on K = [[1,-1],[-1,0]].
        d = (ident+quarter*x+4*y) % m
        upper = (ident+8*x+quarter*y) % m
        left = (ident+4*x+2*quarter*y) % m
        bound = 1 << (5*self.length)
        self.work.charge(100+2*self.length.bit_length())
        if not (0 < d <= bound and 0 < upper <= bound and 0 < left <= 2*bound):
            return None
        total = d+upper+left
        discriminant = total*total-4*(upper*left+(1 << (4*self.length)))
        if discriminant < 0:
            return None
        root = isqrt(discriminant)
        if root*root != discriminant or (total-root)%2:
            return None
        a = (total-root)//2
        b, c = upper-a, left-a
        if min(a, b, c) < 0:
            return None
        letters = []
        # Strip the first nonnegative matrix. The two images of positive slopes are disjoint.
        for _ in range(self.length):
            self.work.charge(12)
            if a+b > c+d:
                if a%16 or b%16:
                    return None
                a, b = a//16-c, b//16-d
                letters.append(0)
            else:
                if c < a or d < b or (c-a)%16 or (d-b)%16:
                    return None
                c, d = (c-a)//16, (d-b)//16
                letters.append(1)
            if min(a, b, c, d) < 0:
                return None
        return tuple(letters) if (a, b, c, d) == (1, 0, 0, 1) else None


def marked_letters(suffix):
    """Expand the anchored depth-two representative including its changed first tile."""
    return (1, 1, 1, 0)+tuple(v ^ bit for bit in suffix for v in (0, 1, 1, 0))


def zero_slice(letters, sign, work):
    """Direct signed site transfer at z=0 for independent verification of every slice entry."""
    stride = 2*len(letters)+1
    a, b, c, d = {0:1}, {}, {}, {0:1}
    def advance(left, right, shift, phase):
        total = {i:phase*v for i, v in left.items()}
        for i, v in right.items():
            total[i] = total.get(i, 0)+phase*v
        work.peak_table = max(work.peak_table, len(total), len(left))
        work.charge(1+4*len(left)+3*len(right)+len(total))
        return {i:v for i, v in total.items() if v}, {i+shift:v for i, v in left.items()}
    seam_bit = int(sign == -1)
    for letter in letters:
        for i, base in enumerate((0, seam_bit, 1, 1-seam_bit)):
            shift = 1 if i%2 == 0 else stride
            phase = 1-2*(base ^ letter)
            a, b = advance(a, b, shift, phase)
            c, d = advance(c, d, shift, phase)
    for i, v in d.items():
        a[i] = a.get(i, 0)+v
    work.peak_table = max(work.peak_table, len(a))
    work.charge(3*len(d)+2*len(a))
    return {(i%stride, i//stride):v for i, v in a.items() if v}


@dataclass(frozen=True)
class MarkedSuffix:
    sign: int
    suffix: tuple
    # Each entry gives the aligned clean root at depth two, three, ... .
    roots: tuple


def recover_marked_slice(coefficients, work):
    """Recognize a sparse signed z=0 slice and recover all compatible anchored depths >=2."""
    degree = 0
    work.charge(3)
    for key, value in coefficients.items():
        work.charge(8)
        if (not isinstance(key, tuple) or len(key) != 2 or type(value) is not int
                or type(key[0]) is not int or type(key[1]) is not int):
            return None
        i, j = key
        if j == 0 and value:
            degree = max(degree, i)
    if degree < 8 or degree%8 or len(coefficients) < degree//2+1:
        return None
    tiles = degree//2
    mixed = coefficients.get((1, 1), 0)
    if not mixed or mixed%4:
        return None
    sign = -1 if mixed > 0 else 1
    # Both shores have degree at most 2N. At z=0 a slice is symmetric with like parities.
    for (i, j), v in coefficients.items():
        work.charge(6)
        if (min(i, j) < 0 or max(i, j) > degree or (i-j)%2 or not v
                or coefficients.get((j, i)) != v or abs(v).bit_length() > 4*tiles+1):
            return None
    decoder = MarkedDecoder(tiles//4-1, work)
    values = [p.slice(coefficients, tiles, sign, decoder.modulus, work) for p in decoder.probes]
    suffix = decoder.decode(values)
    if suffix is None:
        return None
    work.charge(tiles)
    actual = zero_slice(marked_letters(suffix), sign, work)
    work.charge(len(actual)+len(coefficients))
    if actual != coefficients:
        return None
    current = (0,)+suffix
    roots = [current]
    while len(current)%2 == 0:
        work.charge(len(current)+1)
        if any(current[i] == current[i+1] for i in range(0, len(current), 2)):
            break
        current = current[::2]
        roots.append(current)
    return MarkedSuffix(sign, suffix, tuple(roots))
