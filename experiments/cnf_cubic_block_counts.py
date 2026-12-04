"""Exact conditional counts for XORs of indicators of at most three affine equations."""
from dataclasses import dataclass
from math import prod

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
    groups: tuple[tuple[int, ...], ...] | None = None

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


def _relations(rows, pivots):
    """Fundamental circuits relative to the selected independent input rows."""
    independent = {tag.bit_length() - 1 for _, tag in pivots.values()}
    for j, row in enumerate(rows):
        if j not in independent:
            yield (1 << j) ^ coordinates(row, pivots)


def _independent_groups(rows, block_masks, pivots):
    """Find the finest direct sum that keeps each active block intact."""
    if len(pivots) == len(rows):
        return tuple((j,) for j in range(len(block_masks)))
    parents = list(range(len(block_masks)))
    sizes = [1] * len(parents)

    def root(i):
        while i != parents[i]:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    owners = [j for j, mask in enumerate(block_masks) for _ in range(mask.bit_count())]
    for relation in _relations(rows, pivots):
        representative = root(owners[relation.bit_length() - 1])
        while relation:
            bit = relation & -relation
            other = root(owners[bit.bit_length() - 1])
            if other != representative:
                if sizes[other] > sizes[representative]:
                    representative, other = other, representative
                parents[other] = representative
                sizes[representative] += sizes[other]
            relation ^= bit

    groups = {}
    for j in range(len(block_masks)):
        groups.setdefault(root(j), []).append(j)
    return tuple(tuple(group) for group in groups.values())


@dataclass
class _Plan:
    rows: list
    block_masks: list
    target: int
    pivots: dict
    route: str
    states: int
    separator: int | None
    members: dict


def _plan(rows, block_masks, target, pivots, split_shared):
    rank = len(pivots)
    coupling = len(rows) - rank
    route = "characters" if coupling <= rank else "image"
    states = 1 << min(rank, coupling)
    separator, members = None, {}
    if split_shared and states > 2 and coupling < len(block_masks):
        separator, members = _shared_line(rows, block_masks, coupling)
        if separator is not None:
            route, states = "shared_parity", 2
    return _Plan(rows, block_masks, target, pivots, route, states, separator, members)


def _group_plan(whole, group, split_shared):
    rows, block_masks, target = [], [], 0
    for j in group:
        mask = whole.block_masks[j]
        size = mask.bit_count()
        start = mask.bit_length() - size
        block_masks.append(((1 << size) - 1) << len(rows))
        target |= ((whole.target & mask) >> start) << len(rows)
        rows.extend(whole.rows[start:start + size])
    return _plan(rows, block_masks, target, binary_basis(rows), split_shared)


def _bias(plan):
    """Even minus odd on the attainable syndromes, before free physical multiplicity."""
    rows, block_masks, target = plan.rows, plan.block_masks, plan.target
    pivots = plan.pivots
    if plan.route == "shared_parity":
        members = plan.members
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
        return bias
    if plan.route == "characters":
        # A dependent input row gives a relation with that row as its newest bit.
        relations = list(_relations(rows, pivots))
        local_weights = [(mask, (1 << mask.bit_count()) - 2) for mask in block_masks]
        total = 0
        for character in _span(relations):
            weight = -1 if (character & target).bit_count() & 1 else 1
            for mask, zero_frequency_weight in local_weights:
                weight *= -2 if character & mask else zero_frequency_weight
            total += weight
        return total // plan.states

    # Columns at the pivot coordinates form a basis for the attainable syndromes.
    columns = [sum(((row >> bit) & 1) << j for j, row in enumerate(rows)) for bit in pivots]
    admitted = 0
    for syndrome in _span(columns):
        difference = syndrome ^ target
        admitted += sum(difference & mask == 0 for mask in block_masks) & 1
    return (1 << len(pivots)) - 2 * admitted


def count_products(width, products, fixed=0, values=0, *, constant=0, max_states=None,
                   split_shared=True, split_components=True):
    """Count in physical labels. Each product is (parity masks, required syndrome).

    Inputs may use repeated or dependent masks. A count of None means the total
    number of planned states exceeds the budget. All linear preprocessing runs.
    Groups identify active blocks by their zero-based index in the supplied recipe.
    """
    if width < 0 or fixed < 0 or fixed.bit_length() > width or values < 0 or values & ~fixed:
        raise ValueError("invalid width or partial assignment")
    if constant not in (0, 1) or (max_states is not None and max_states < 0):
        raise ValueError("invalid constant or state budget")

    rows = []
    block_masks = []
    target = 0
    active_indices = []
    for index, (masks, syndrome) in enumerate(products):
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
        active_indices.append(index)
        block_masks.append(((1 << len(local)) - 1) << len(rows))
        for equation, _ in local.values():
            target |= (equation & 1) << len(rows)
            rows.append(equation >> 1)

    pivots = binary_basis(rows)
    rank = len(pivots)
    groups = _independent_groups(rows, block_masks, pivots) if split_components else None
    coupling = len(rows) - rank
    # All blocks sharing a nonzero parity belong to one component.
    search_whole = split_shared and (groups is None or any(len(g) > coupling for g in groups))
    whole = _plan(rows, block_masks, target, pivots, search_whole)
    plans = [whole]
    if groups is not None:
        if len(groups) > 1 and whole.states > 2:
            # Independent singleton indicators can all use one zero-character state.
            singletons = tuple(g[0] for g in groups if len(g) == 1)
            batches = [g for g in groups if len(g) > 1]
            if singletons:
                batches.append(singletons)
            if len(batches) < whole.states:
                candidates = [_group_plan(whole, group, split_shared) for group in batches]
                if sum(p.states for p in candidates) < whole.states:
                    plans = candidates
        groups = tuple(tuple(active_indices[i] for i in g) for g in groups)

    states = sum(p.states for p in plans)
    route = whole.route if plans[0] is whole else "components"
    separator = whole.separator if plans[0] is whole else None
    info = (len(block_masks), len(rows), rank, route, states)
    if max_states is not None and states > max_states:
        return CountResult(None, *info, 0, separator, groups)

    bias = prod(_bias(plan) for plan in plans)
    admitted = ((1 << rank) - (-bias if constant else bias)) // 2
    multiplicity = width - fixed.bit_count() - rank
    return CountResult(admitted << multiplicity, *info, states, separator, groups)


def count_anf(width, terms, fixed=0, values=0, *, max_states=None, split_components=True):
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
                          max_states=max_states, split_components=split_components)
