"""Exact conditional counts for XORs of indicators of at most three affine equations."""
from dataclasses import dataclass

from .cnf_palette_cyclic_minor import binary_basis, coordinates


@dataclass(frozen=True)
class CountResult:
    count: int | None
    active_blocks: int
    local_dimensions: int
    joint_rank: int
    route: str
    states_needed: int
    states_visited: int
    separator: int | None

    @property
    def coupling_rank(self):
        return self.local_dimensions - self.joint_rank


def _span(basis):
    """Enumerate the span in Gray order, retaining one vector."""
    word = 0
    yield word
    for i in range(1, 1 << len(basis)):
        word ^= basis[(i & -i).bit_length() - 1]
        yield word


def _shared_line(rows, block_masks, coupling):
    """Find a parity accounting for all coupling and its required value in each incident block."""
    occurrences = {}
    start = 0
    for j, mask in enumerate(block_masks):
        end = mask.bit_length()
        for i, parity in enumerate(_span(rows[start:end])):
            if parity:
                # The Gray code selects the local equations whose XOR equals this parity.
                combination = (i ^ (i >> 1)) << start
                occurrences.setdefault(parity, []).append((j, combination))
        start = end
    for parity, members in occurrences.items():
        if len(members) == coupling + 1:
            return parity, dict(members)
    return None, {}


def count_products(width, products, fixed=0, values=0, *, constant=0, max_states=None,
                   split_shared=True):
    """Count in physical labels. Each product is (parity masks, required syndrome).

    Inputs may use repeated or dependent masks. A count of None denotes an
    enumeration over the supplied budget. The linear preprocessing still runs.
    """
    if width < 0 or fixed < 0 or fixed.bit_length() > width or values < 0 or values & ~fixed:
        raise ValueError("invalid width or partial assignment")
    if constant not in (0, 1) or (max_states is not None and max_states < 0):
        raise ValueError("invalid constant or state budget")

    rows = []
    block_masks = []
    target = 0
    for masks, syndrome in products:
        masks = tuple(masks)
        if len(masks) > 3 or syndrome < 0 or syndrome.bit_length() > len(masks):
            raise ValueError("expected at most three affine equations and a matching syndrome")
        if any(m < 0 or m.bit_length() > width for m in masks):
            raise ValueError("parity mask exceeds input width")
        # The low bit holds the right-hand side. A constant pivot is 0 = 1.
        local = binary_basis(
            ((mask & ~fixed) << 1) | (((syndrome >> j) ^ (mask & values).bit_count()) & 1)
            for j, mask in enumerate(masks)
        )
        if 0 in local:
            continue
        if not local:
            constant ^= 1
            continue
        block_masks.append(((1 << len(local)) - 1) << len(rows))
        for equation, _ in local.values():
            target |= (equation & 1) << len(rows)
            rows.append(equation >> 1)

    pivots = binary_basis(rows)
    rank = len(pivots)
    dimensions = len(rows)
    free = width - fixed.bit_count()
    coupling = dimensions - rank
    route = "characters" if coupling <= rank else "image"
    states = 1 << min(rank, coupling)
    separator = None
    if split_shared and states > 2 and coupling < len(block_masks):
        separator, members = _shared_line(rows, block_masks, coupling)
        if separator is not None:
            route, states = "shared_parity", 2
    result_info = (len(block_masks), dimensions, rank, route, states)
    if max_states is not None and states > max_states:
        return CountResult(None, *result_info, 0, separator)

    if route == "shared_parity":
        # On either slice the sum of local dimensions drops to joint rank - 1.
        # Every allowed tuple of local labels now occurs exactly once in the image.
        bias = 0
        for side in (0, 1):
            weight = 1
            for j, mask in enumerate(block_masks):
                local_size = 1 << mask.bit_count()
                if j in members:
                    requirement = (members[j] & target).bit_count() & 1
                    weight *= (local_size // 2) - 2 * (side == requirement)
                else:
                    weight *= local_size - 2
            bias += weight
        admitted = ((1 << rank) - (-bias if constant else bias)) // 2
    elif route == "characters":
        # A dependent input row gives a relation with that row as its newest bit.
        independent = {tag.bit_length() - 1 for _, tag in pivots.values()}
        relations = [(1 << j) ^ coordinates(row, pivots)
                     for j, row in enumerate(rows) if j not in independent]
        local_weights = [(mask, (1 << mask.bit_count()) - 2) for mask in block_masks]
        total = 0
        for character in _span(relations):
            weight = -1 if (character & target).bit_count() & 1 else 1
            for mask, zero_frequency_weight in local_weights:
                weight *= -2 if character & mask else zero_frequency_weight
            total += weight
        bias = total // states
        if constant:
            bias = -bias
        admitted = ((1 << rank) - bias) // 2
    else:
        # Columns at the pivot coordinates form a basis for the attainable syndromes.
        columns = [sum(((row >> bit) & 1) << j for j, row in enumerate(rows)) for bit in pivots]
        admitted = 0
        for syndrome in _span(columns):
            difference = syndrome ^ target
            admitted += (constant + sum(difference & mask == 0 for mask in block_masks)) & 1
    return CountResult(admitted << (free - rank), *result_info, states, separator)


def count_anf(width, terms, fixed=0, values=0, *, max_states=None):
    """Count a physical cubic in square-free ANF, with no supplied factorization."""
    if width < 0 or fixed < 0 or fixed.bit_length() > width or values < 0 or values & ~fixed:
        raise ValueError("invalid width or partial assignment")
    active = set()
    for term in terms:
        if term < 0 or term.bit_length() > width or term.bit_count() > 3:
            raise ValueError("expected a square-free monomial of degree at most three")
        if not term & (fixed ^ values):
            active.symmetric_difference_update((term & ~fixed,))

    def monomials():
        for term in sorted(active):
            if term:
                bits = []
                while term:
                    bit = term & -term
                    bits.append(bit)
                    term ^= bit
                yield bits, (1 << len(bits)) - 1

    return count_products(width, monomials(), fixed, values, constant=int(0 in active),
                          max_states=max_states)
