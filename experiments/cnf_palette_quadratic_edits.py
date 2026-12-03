"""Recover a quadratic plus exact point exceptions on an anonymous parity plane."""
from bisect import bisect_left
from contextlib import closing
from dataclasses import dataclass

from . import cnf_palette_quadratic as quadratic

indexed = quadratic.indexed


@dataclass(frozen=True)
class EditedQuadratic(quadratic.Quadratic):
    # Sorted assignments of the free input coordinates. Parity fixes the output.
    exceptions: tuple

    @property
    def words(self):
        limbs = (len(self.neighbors)+63)//64
        return super().words + 3 + len(self.exceptions)*(1+limbs)

    def value(self, ones, meter):
        limbs = (len(self.neighbors)+63)//64
        meter.visit('lookup_quadratic_exception', 3*limbs + (2+limbs)*(1+len(self.exceptions).bit_length()))
        inputs = ones & ((1 << (len(self.neighbors)-1))-1)
        i = bisect_left(self.exceptions,inputs)
        flipped = i < len(self.exceptions) and self.exceptions[i] == inputs
        return super().value(ones,meter) ^ flipped

    def alternative_flats(self, meter):
        """Return (origin, pairs of normal masks) generating every other in-radius background."""
        k = len(self.neighbors)-1
        limbs = (k+63)//64
        meter.visit('check_quadratic_boundary', 4+limbs)
        if 8*len(self.exceptions) != 1 << k:
            return 0,()
        origin = self.exceptions[0]
        with indexed.workspace(meter):
            meter.reserve((k+24)*(limbs+2)+24)
            meter.visit('initialize_quadratic_edit_span', k+3)
            pivots = [0]*k
            dimension = 0
            for point in self.exceptions:
                meter.visit('span_quadratic_edits', 3+limbs)
                row = point ^ origin
                while row:
                    meter.visit('span_quadratic_edits', 5+2*limbs)
                    i = row.bit_length()-1
                    if not pivots[i]:
                        pivots[i] = row
                        dimension += 1
                        if dimension > k-2:
                            return origin,()
                        break
                    row ^= pivots[i]
            meter.visit('read_quadratic_edit_pivots', 2*k+3)
            normals = [0]
            for i,row in enumerate(pivots):
                if row:
                    continue
                normal = 1 << i
                for j,pivot in enumerate(pivots):
                    meter.visit('solve_quadratic_flat_normals', 5+4*limbs)
                    if (pivot & normal).bit_count()%2:
                        normal |= 1 << j
                meter.visit('extend_quadratic_flat_normals', len(normals)*(2+limbs))
                normals += [normal ^ other for other in normals]
            # Each two-dimensional normal space has three nonzero elements.
            # Its two smallest elements give a unique pair of affine equations.
            meter.visit('list_quadratic_flats', len(normals)**2*(5+limbs))
            flats = tuple((a,b) for a in normals for b in normals if 0 < a < b < (a ^ b))
            return origin,flats

    def _restricted(self, base, pivot, rest, slope, offset, meter):
        background = super()._restricted(base,pivot,rest,slope,offset,meter)
        limbs = (len(self.neighbors)+63)//64
        meter.visit('bound_quadratic_exceptions', 6+4*limbs)
        if not background:
            # All feasible upper assignments miss. Any feasible edit creates a hit.
            fixed = ~(rest | pivot)
            for x in self.exceptions:
                meter.visit('intersect_quadratic_exception', 6+5*limbs)
                even = x | ((x.bit_count()%2) << (len(self.neighbors)-1))
                if (even ^ base) & fixed == 0:
                    return True
            return False
        # A nonempty quadratic zero set in dimension s has at least 2^(s-2)
        # points for s >= 2. When edits could erase it, the cube has <= 4t points.
        if rest.bit_count() >= len(self.exceptions).bit_length()+2:
            return True
        subset = rest
        while True:
            meter.visit('check_small_quadratic_cube', 8+6*limbs)
            x = base ^ subset ^ (pivot if subset.bit_count()%2 else 0)
            if self.value(x,meter) ^ ((x & slope).bit_count()%2) ^ offset == 0:
                return True
            if not subset:
                return False
            subset = (subset-1) & rest


@dataclass(frozen=True)
class TiedFaces:
    points: tuple


def _vote(truth, high_masks, meter, closed):
    """Fit the forced coefficients, or expose a tied vote at the closed radius."""
    k = len(high_masks)
    n = 1 << k
    chunks = (n+63)//64
    limbs = (k+64)//64
    residual = truth
    rows = [0]*(k+1)
    for i,high in enumerate(high_masks):
        meter.visit('quadratic_face_votes', 3*chunks)
        derivative = truth ^ (truth >> (1 << i))
        for j in range(i):
            meter.visit('quadratic_face_votes', 12*chunks + 4*limbs + 12)
            other = high_masks[j]
            squares = (derivative ^ (derivative >> (1 << j))) & ~(high | other)
            count = squares.bit_count()
            if 2*count == n//4:
                if not closed:
                    return None
                # A candidate on the boundary has one discrepancy on each
                # face voting against it. Select a face of each parity.
                meter.visit('select_tied_quadratic_faces', 15*chunks + 36*limbs)
                zeros = ((1 << n)-1) & ~(high | other | squares)
                origins = [(mask & -mask).bit_length()-1 for mask in (zeros,squares)]
                return TiedFaces(tuple(x ^ delta for x in origins
                                       for delta in (0,1 << i,1 << j,(1 << i)|(1 << j))))
            if 2*count > n//4:
                rows[i] |= 1 << j
                rows[j] |= 1 << i
                residual ^= high & other

    slope = 0
    for i,high in enumerate(high_masks):
        meter.visit('quadratic_edge_votes', 9*chunks + 4*limbs + 8)
        edges = (residual ^ (residual >> (1 << i))) & ~high
        count = edges.bit_count()
        if 2*count == n//2:
            return None
        if 2*count > n//2:
            slope |= 1 << i
            residual ^= high
    meter.visit('certify_quadratic_distance', 7*chunks+8)
    offset = int(2*residual.bit_count() > n)
    if offset:
        residual ^= (1 << n)-1
    size = residual.bit_count()
    if size > n//8 or (not closed and size == n//8):
        return None
    return tuple(rows), slope, offset, residual


def _backgrounds(table, k, meter, closed, all_backgrounds):
    n = 1 << k
    chunks = (n+63)//64
    limbs = (k+64)//64
    byte_count = (n+7)//8
    with indexed.workspace(meter):
        meter.reserve(2*byte_count + (k+18)*chunks + (k+2)*(limbs+5) + 32)
        meter.visit('pack_quadratic_truth', 8*n + 3*chunks)
        packed = bytearray(byte_count)
        for x,value in enumerate(table):
            packed[x//8] |= value << (x%8)
        truth = int.from_bytes(packed,'little')
        high_masks = []
        for i in range(k):
            step = 1 << i
            width = 2*step
            meter.visit('build_quadratic_vote_masks', 5 + 6*((width+63)//64))
            mask = ((1 << step)-1) << step
            while width < n:
                width *= 2
                meter.visit('build_quadratic_vote_masks', 4 + 3*((width+63)//64))
                mask |= mask << (width//2)
            high_masks.append(mask)

        first = _vote(truth,high_masks,meter,closed)
        if not isinstance(first,TiedFaces):
            return [] if first is None else [first]
        candidates = []
        for x in first.points:
            meter.visit('probe_tied_quadratic_face', 5*chunks+4)
            flip = 1 << x
            found = _vote(truth ^ flip,high_masks,meter,False)
            if found is None:
                continue
            rows,slope,offset,residual = found
            errors = residual ^ flip
            meter.visit('verify_boundary_candidate', (len(candidates)+3)*chunks)
            if errors.bit_count() != n//8:
                raise AssertionError('tied votes require the full half-distance radius')
            if any(previous[3] == errors for previous in candidates):
                continue
            meter.reserve(chunks + (k+2)*(limbs+2) + 6)
            candidates.append((rows,slope,offset,errors))
            if not all_backgrounds:
                break
        return candidates


def descriptions(table, k, meter, *, closed=True, all_backgrounds=False):
    """Use majority votes and at most eight one-point probes, preserving all edits."""
    with closing(quadratic.descriptions(table,k,meter)) as options:
        exact = next(options,None)
    if exact is not None:
        yield exact
        return
    if k < 3:
        return

    candidates = _backgrounds(table,k,meter,closed,all_backgrounds)
    n = 1 << k
    chunks = (n+63)//64
    limbs = (k+64)//64
    byte_count = (n+7)//8
    # Release the voting masks before expanding the packed discrepancy vectors.
    with indexed.workspace(meter):
        meter.reserve(len(candidates)*(chunks+(k+2)*(limbs+2)+6))
        if all_backgrounds:
            # The list-audit caller can keep every yielded description simultaneously.
            meter.visit('size_quadratic_candidate_list', len(candidates)*(chunks+3))
            meter.reserve(sum(8 + c[3].bit_count()*(1+limbs) for c in candidates))
        for rows,slope,offset,residual in candidates:
            size = residual.bit_count()
            with indexed.workspace(meter):
                meter.reserve(byte_count + (size+1)*(limbs+3) + 32)
                meter.visit('retain_quadratic_exceptions', 4*byte_count + size*(10+4*limbs))
                exceptions = []
                for i,byte in enumerate(residual.to_bytes(byte_count,'little')):
                    while byte:
                        bit = byte & -byte
                        byte ^= bit
                        exceptions.append(8*i + bit.bit_length()-1)
                yield k, 0, EditedQuadratic(rows,tuple(exceptions)), slope, offset


def recover(scopes, arity, meter):
    return quadratic.single.recover_count_rule(scopes,arity,meter,descriptions)
