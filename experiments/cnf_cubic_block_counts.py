"""Exact conditional counts for XORs of indicators of at most three affine equations."""
from collections import Counter
from dataclasses import dataclass, replace
from itertools import combinations
from math import prod

from .cnf_cubic_complete_grid import GridPlan, grid_incidence, rectangular_holes
from .cnf_cubic_grid_boundaries import BoundaryGridPlan, boundary_grid_plan
from .cnf_cubic_grid_holes import HoleGridPlan, hole_grid_plan
from .cnf_cubic_point_classes import PointClassPlan
from .cnf_cubic_matched_pairs import MatchedPairPlan
from .cnf_cubic_cross_components import CrossComponentPlan
from .cnf_cubic_shore_orbits import ShoreOrbitPlan
from .cnf_cubic_pair_signs import PairSignPlan, pair_sign_plan
from .cnf_cubic_plane_covers import cheapest_cover, cover_choices
from .cnf_palette_cyclic_minor import binary_basis, coordinates


@dataclass(frozen=True)
class Interface:
    """Each equation lists physical parity masks, one per group, whose XOR is zero."""
    groups: tuple[tuple[int, ...], ...]
    equations: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class ThreeBlockScan:
    groups: tuple[tuple[int, ...], ...]
    participating_occurrences: int
    distinct_parities: int
    pair_probes: int
    bridging_triples: int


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
    interface: Interface | None = None
    three_block_scan: ThreeBlockScan | None = None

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


def _response_spaces(rows, block_masks, pivots):
    """Local column spaces in the dual of the global dependency space."""
    columns = [0] * len(rows)
    for k, relation in enumerate(_relations(rows, pivots)):
        while relation:
            bit = relation & -relation
            columns[bit.bit_length() - 1] |= 1 << k
            relation ^= bit
    spaces = []
    start = 0
    for mask in block_masks:
        end = mask.bit_length()
        basis = [v for v, _ in binary_basis(columns[start:end]).values()]
        spaces.append(tuple(sorted(v for v in _span(basis) if v)))
        start = end
    return spaces


def _planes(space):
    # Each plane is enumerated once by its two smallest nonzero vectors.
    for a, b in combinations(space, 2):
        c = a ^ b
        if b < c:
            yield (a, b, c)


def _excludes_short_relations(spaces, dimension):
    """A spanning set of dual vectors seen in four blocks certifies support at least four."""
    frequency = Counter(v for space in spaces for v in space)
    return len(binary_basis(v for v, count in frequency.items() if count >= 4)) == dimension


def _response_groups(spaces):
    """Group by the unique minimal observed nonzero subspace, declining ambiguity."""
    seeds = set()
    labels = {}
    for space in sorted(set(spaces), key=len):
        contained = [(v,) for v in space if (v,) in seeds]
        if len(space) == 7:
            contained.extend(plane for plane in _planes(space) if plane in seeds)
        if len(contained) > 1:
            return None
        if contained:
            labels[space] = contained[0]
        else:
            labels[space] = space
            seeds.add(space)
    groups = {}
    for j, space in enumerate(spaces):
        groups.setdefault(labels[space], []).append(j)
    return tuple(tuple(g) for g in groups.values())


def _plane_supports(spaces):
    """Block indices incident to each shared plane, deduplicated by membership."""
    members = {}
    for j, space in enumerate(spaces):
        for plane in _planes(space):
            members.setdefault(plane, []).append(j)
    return tuple(sorted({tuple(group) for group in members.values() if len(group) > 1}))


def _plane_groups(spaces, supports=None):
    """Join blocks whose two response spaces share a plane."""
    if supports is None:
        supports = _plane_supports(spaces)
    return _connected_groups(len(spaces), ((g[0], j) for g in supports for j in g[1:]))


def _response_partitions(spaces):
    yield _response_groups(spaces), ()
    supports = _plane_supports(spaces)
    yield _plane_groups(spaces, supports), supports


def _connected_groups(count, edges):
    parents = list(range(count))
    sizes = [1] * len(parents)

    def root(i):
        while i != parents[i]:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for left, right in edges:
        left, right = root(left), root(right)
        if left != right:
            if sizes[left] < sizes[right]:
                left, right = right, left
            parents[right] = left
            sizes[left] += sizes[right]

    groups = {}
    for j in range(count):
        groups.setdefault(root(j), []).append(j)
    return tuple(tuple(group) for group in groups.values())


def _independent_groups(rows, block_masks, pivots):
    """Find the finest direct sum that keeps each active block intact."""
    if len(pivots) == len(rows):
        return tuple((j,) for j in range(len(block_masks)))
    owners = [j for j, mask in enumerate(block_masks) for _ in range(mask.bit_count())]

    def edges():
        for relation in _relations(rows, pivots):
            owner = owners[relation.bit_length() - 1]
            while relation:
                bit = relation & -relation
                yield owner, owners[bit.bit_length() - 1]
                relation ^= bit

    return _connected_groups(len(block_masks), edges())


def _overlap_groups(rows, block_masks):
    """Join blocks sharing a nonzero parity. Each block exposes at most seven."""
    def edges():
        first = {}
        start = 0
        for j, mask in enumerate(block_masks):
            end = mask.bit_length()
            for parity in _span(rows[start:end]):
                if parity:
                    owner = first.setdefault(parity, j)
                    if owner != j:
                        yield owner, j
            start = end

    return _connected_groups(len(block_masks), edges())


def _three_block_scan(whole, overlaps):
    """Join support-three relations after projecting the dependency space onto each block."""
    masks = whole.block_masks
    starts = [mask.bit_length() - mask.bit_count() for mask in masks]
    row_owner = [j for j, mask in enumerate(masks) for _ in range(mask.bit_count())]
    projections = [set() for _ in masks]
    for relation in _relations(whole.rows, whole.pivots):
        while relation:
            j = row_owner[(relation & -relation).bit_length() - 1]
            local = relation & masks[j]
            projections[j].add(local >> starts[j])
            relation ^= local

    owners = {}
    occurrences = 0
    for group_id, group in enumerate(overlaps):
        for j in group:
            rows = whole.rows[starts[j]:masks[j].bit_length()]
            basis = [v for v, _ in binary_basis(projections[j]).values()]
            for coeff in _span(basis):
                if coeff:
                    owners[_combination(rows, coeff)] = group_id
                    occurrences += 1

    hits = 0

    def edges():
        nonlocal hits
        # Sorting gives only one accepted ordering a < b < a^b per physical triple.
        for a, b in combinations(sorted(owners), 2):
            c = a ^ b
            if c > b and c in owners:
                i, j, k = owners[a], owners[b], owners[c]
                if i != j or i != k:
                    hits += 1
                    yield i, j
                    yield i, k

    components = _connected_groups(len(overlaps), edges())
    groups = tuple(sorted(tuple(sorted(j for i in component for j in overlaps[i]))
                          for component in components))
    size = len(owners)
    return ThreeBlockScan(groups, occurrences, size, size * (size - 1) // 2, hits)


def _active_partition(partition, input_count, active_indices):
    seen = set()
    indices = {original: i for i, original in enumerate(active_indices)}
    groups = []
    for group in partition:
        active = []
        for j in group:
            if not isinstance(j, int) or not 0 <= j < input_count or j in seen:
                raise ValueError("partition must cover each input block exactly once")
            seen.add(j)
            if j in indices:
                active.append(indices[j])
        if active:
            groups.append(tuple(active))
    if len(seen) != input_count:
        raise ValueError("partition must cover each input block exactly once")
    return tuple(groups)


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


def _bias(plan, twist=0):
    """Signed sum on the attainable syndromes, weighted by the given character."""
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
                frequency = twist & mask
                trigger_sign = -1 if (frequency & target).bit_count() & 1 else 1
                if j in members:
                    direction = members[j]
                    requirement = (direction & target).bit_count() & 1
                    uniform = int(frequency == 0) + (1 - 2 * side) * (frequency == direction)
                    weight *= (local_size // 2) * uniform - 2 * trigger_sign * (side == requirement)
                else:
                    weight *= local_size * (frequency == 0) - 2 * trigger_sign
            bias += weight
        return bias
    if plan.route == "characters":
        # A dependent input row gives a relation with that row as its newest bit.
        relations = list(_relations(rows, pivots))
        local_weights = [(mask, (1 << mask.bit_count()) - 2) for mask in block_masks]
        total = 0
        for character in _span(relations):
            character ^= twist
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
        admitted += (sum(difference & mask == 0 for mask in block_masks)
                     + (syndrome & twist).bit_count()) & 1
    return (1 << len(pivots)) - 2 * admitted


def _combination(vectors, mask):
    result = 0
    while mask:
        bit = mask & -mask
        result ^= vectors[bit.bit_length() - 1]
        mask ^= bit
    return result


def _crossing_relations(plans):
    # Independent bases *within* groups leave exactly the cross-group relations.
    physical, tags = [], []
    offset = 0
    for plan in plans:
        for parity, tag in plan.pivots.values():
            physical.append(parity)
            tags.append(tag << offset)
        offset += len(plan.rows)
    return tuple(_combination(tags, rel) for rel in _relations(physical, binary_basis(physical)))


def _fragments(plans, word):
    for plan in plans:
        width = len(plan.rows)
        yield word & ((1 << width) - 1)
        word >>= width


def _interface_bias(plans, relations):
    total = 0
    for channel in _span(relations):
        total += prod(_bias(p, part) for p, part in zip(plans, _fragments(plans, channel)))
    return total // (1 << len(relations))


def _price_interface(whole, groups, split_shared, current_states):
    # There must be a crossing equation and at least one local state per group.
    if len(groups) < 2 or 2 * (1 + len(groups)) >= current_states:
        return None
    pieces = [_group_plan(whole, group, split_shared) for group in groups]
    crossing_rank = sum(len(p.pivots) for p in pieces) - len(whole.pivots)
    cost = (1 + sum(p.states for p in pieces)) << crossing_rank
    if crossing_rank and cost < current_states:
        return pieces, cost, crossing_rank
    return None


def _price_grid(whole, spaces, choices, allow_holes, grid_boundaries, pair_signs, point_classes, matched_pairs,
                cross_components, periodic_cycles, two_mark_cycles, shore_orbits, cycle_windows, cycle_intervals,
                split_intervals, half_squares, cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles, compile_limit):
    axes = grid_incidence(spaces, choices, len(whole.rows) - len(whole.pivots), allow_holes)
    if axes is None:
        return None
    r, c, basis, missing = axes
    rectangles = rectangular_holes(missing)
    if rectangles is None and not grid_boundaries:
        return None
    phase = sum(((rel & whole.target).bit_count() & 1) << k
                for k, rel in enumerate(_relations(whole.rows, whole.pivots)))
    twist = coordinates(phase, basis)
    if not missing:
        return GridPlan(r, c, twist)
    if rectangles is not None:
        return hole_grid_plan(r, c, twist, rectangles)
    if pair_signs:
        plan = pair_sign_plan(r, c, twist, missing, point_classes=point_classes, matched_pairs=matched_pairs,
                              cross_components=cross_components, periodic_cycles=periodic_cycles,
                              two_mark_cycles=two_mark_cycles, shore_orbits=shore_orbits, cycle_windows=cycle_windows,
                              cycle_intervals=cycle_intervals, split_intervals=split_intervals, half_squares=half_squares,
                              cycle_cuts=cycle_cuts, run_powers=run_powers, tile_words=tile_words, nested_tiles=nested_tiles, edited_tiles=edited_tiles, compile_limit=compile_limit)
        if plan is not None:
            return plan
    return boundary_grid_plan(r, c, twist, missing)


def _price_plane_covers(whole, spaces, supports, split_shared, current_states, compressed_grids, grid_holes,
                        grid_boundaries, pair_signs, point_classes, matched_pairs, cross_components,
                        periodic_cycles, two_mark_cycles, shore_orbits, cycle_windows, cycle_intervals,
                        split_intervals, half_squares, cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles, compile_limit):
    choices = cover_choices(len(whole.block_masks), supports)
    if choices.status != "resolved":
        return None
    pieces = {}

    def price(group):
        local = _group_plan(whole, group, split_shared)
        pieces[group] = local
        return len(local.pivots), local.states

    rank = len(whole.pivots)
    grid = None
    if compressed_grids and len(whole.rows) == 3 * len(spaces):
        grid = _price_grid(whole, spaces, choices, grid_holes, grid_boundaries, pair_signs, point_classes,
                           matched_pairs, cross_components, periodic_cycles, two_mark_cycles,
                           shore_orbits, cycle_windows, cycle_intervals, split_intervals, half_squares,
                           cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles, compile_limit)
        if grid is not None:
            left, right = choices.alternatives[0]
            r, c = len(left), len(right)
            # Only the row's own check lies entirely in a row group. Each column
            # touches at least two rows. The remaining 1+c checks cross groups.
            lower_bound = min((1 + r) << (1 + c), (1 + c) << (1 + r))
            if grid.states < min(lower_bound, current_states):
                return (), grid
    cover = cheapest_cover(choices, price, rank)
    if grid is not None and grid.states < min(cover.states, current_states):
        return (), grid
    if cover.states < current_states:
        plans = [pieces[group] for group in cover.groups]
        crossing = sum(len(p.pivots) for p in plans) - rank
        if crossing:
            return cover.groups, (plans, cover.states, crossing)
    return None


def _choose_interface(whole, states, max_states, hinted, direct_groups, split_shared,
                      three_block_relations, response_groups, plane_covers, compressed_grids, grid_holes,
                      grid_boundaries, pair_signs, point_classes, matched_pairs, cross_components,
                      periodic_cycles, two_mark_cycles, shore_orbits, cycle_windows, cycle_intervals,
                      split_intervals, half_squares, cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles):
    if hinted is not None:
        return hinted, _price_interface(whole, hinted, split_shared, states), None
    overlaps = _overlap_groups(whole.rows, whole.block_masks)
    # Overlaps refine direct sums, so equal group counts give the known independent partition.
    same = direct_groups is not None and len(overlaps) == len(direct_groups)
    best = None if same else _price_interface(whole, overlaps, split_shared, states)
    choice = overlaps
    coupling = len(whole.rows) - len(whole.pivots)
    blocks = len(whole.block_masks)
    spaces = None

    def finish_affordable(choice, best, scan, supports=()):
        # A short internal check can reveal just one shore of a sparse grid. Compare
        # that affordable flat plan with the two-shore polynomial before returning.
        if (grid_holes and compressed_grids and plane_covers and response_groups and coupling >= 5
                and len(whole.rows) == 3 * blocks and (coupling - 1)**2 > 4 * blocks):
            local = spaces if spaces is not None else _response_spaces(whole.rows, whole.block_masks, whole.pivots)
            choices = cover_choices(blocks, supports or _plane_supports(local))
            if choices.cover_count == 2 and len(choices.alternatives) == 1:
                left, right = choices.alternatives[0]
                if len(left) * len(right) > blocks:
                    grid = _price_grid(whole, local, choices, True, grid_boundaries,
                                       pair_signs, point_classes, matched_pairs, cross_components,
                                       periodic_cycles, two_mark_cycles, shore_orbits, cycle_windows, cycle_intervals,
                                       split_intervals, half_squares, cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles, max_states)
                    if grid is not None and grid.states < best[1]:
                        return (), grid, scan
        return choice, best, scan

    if best is not None and (max_states is None or best[1] <= max_states):
        return finish_affordable(choice, best, None)

    if response_groups and coupling:
        spaces = _response_spaces(whole.rows, whole.block_masks, whole.pivots)
    scan = None
    if three_block_relations and not same and len(overlaps) > 2:
        if spaces is None or not _excludes_short_relations(spaces, coupling):
            scan = _three_block_scan(whole, overlaps)
            if len(scan.groups) < len(overlaps):
                plan = _price_interface(whole, scan.groups, split_shared, best[1] if best else states)
                if plan is not None:
                    choice, best = scan.groups, plan
                    if max_states is None or best[1] <= max_states:
                        return finish_affordable(choice, best, scan)
    if spaces is not None:
        tried = {overlaps, choice}
        if scan is not None:
            tried.add(scan.groups)
        for proposal, supports in _response_partitions(spaces):
            if proposal is None or proposal in tried:
                continue
            tried.add(proposal)
            plan = _price_interface(whole, proposal, split_shared, best[1] if best else states)
            if plan is not None:
                choice, best = proposal, plan
                if max_states is None or best[1] <= max_states:
                    return finish_affordable(choice, best, scan, supports)
        if plane_covers and supports:
            priced = _price_plane_covers(whole, spaces, supports, split_shared, best[1] if best else states,
                                         compressed_grids, grid_holes, grid_boundaries,
                                         pair_signs, point_classes, matched_pairs, cross_components,
                                         periodic_cycles, two_mark_cycles, shore_orbits, cycle_windows, cycle_intervals,
                                         split_intervals, half_squares, cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles, max_states)
            if priced is not None:
                choice, best = priced
    return choice, best, scan


def count_products(width, products, fixed=0, values=0, *, constant=0, max_states=None,
                   split_shared=True, split_components=True, split_interfaces=True, partition=None,
                   three_block_relations=True, response_groups=True, plane_covers=True, compressed_grids=True,
                   grid_holes=True, grid_boundaries=True, pair_signs=True, point_classes=True, matched_pairs=True,
                   cross_components=True, periodic_cycles=True, two_mark_cycles=True, shore_orbits=True,
                   cycle_windows=True, cycle_intervals=True, split_intervals=True, half_squares=True,
                   cycle_cuts=True, run_powers=True, tile_words=True, nested_tiles=True, edited_tiles=True):
    """Count in physical labels. Each product is (parity masks, required syndrome).

    Inputs may use repeated or dependent masks. A count of None means the total
    number of planned states exceeds the budget. All linear preprocessing runs.
    Groups identify active blocks by their zero-based index in the supplied recipe.
    An optional partition supplies candidate group memberships using all input
    block indices. The counter derives any crossing equations it uses.
    With response_groups enabled, the counter can also group blocks through the
    dual of their dependency space and certify when a short-relation scan is empty.
    Plane covers can choose disjoint supports when shared planes overlap.
    Verified complete grids can sum signed weights by the number of zero row and column bits.
    Disjoint rectangles of missing cells can share signed polynomial factors.
    Other missing graphs can pass signed polynomial messages across up to two vertices.
    Complete pair-incidence charts can instead eliminate a width-two graph of exceptional signs
    or sum weights of interchangeable points, matched pairs or signed cross paths and cycles.
    A periodic cross cycle can reuse a segment trace and determinant, including one changed phase.
    Two changed phases can use half-cycle traces or a recurrence across the clean copies.
    Shore complements can share cycle coefficients and physical factors at fixed total weight.
    Cycle windows combine the signed three-edge correction with exact zero tests at small weights.
    Longer mismatch intervals reuse the determinant of their common half-cycle prefix.
    Split intervals contract two signed path boundaries in symmetric and antisymmetric channels.
    Related closed halves need a single trace and the signed squares of its parity sectors.
    On complementary halves a rolling sign count can select a cheaper quarter fold.
    Runs of a balanced tile and its complement share a two-term trace recurrence.
    An ordered word in these tiles can also be compiled in four matrix coordinates.
    Complementary adjacent tile pairs can recursively generate the same trace coefficients.
    """
    if width < 0 or fixed < 0 or fixed.bit_length() > width or values < 0 or values & ~fixed:
        raise ValueError("invalid width or partial assignment")
    if constant not in (0, 1) or (max_states is not None and max_states < 0):
        raise ValueError("invalid constant or state budget")

    rows = []
    block_masks = []
    target = 0
    active_indices = []
    input_count = 0
    for index, (masks, syndrome) in enumerate(products):
        input_count += 1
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
    interface = None
    relations = ()
    scan = None
    grid = None
    hinted = None if partition is None else _active_partition(partition, input_count, active_indices)
    if split_interfaces and states > 4:
        candidates, best, scan = _choose_interface(whole, states, max_states, hinted, groups, split_shared,
                                                   three_block_relations, response_groups, plane_covers, compressed_grids,
                                                   grid_holes, grid_boundaries, pair_signs, point_classes, matched_pairs,
                                                   cross_components, periodic_cycles, two_mark_cycles,
                                                   shore_orbits, cycle_windows, cycle_intervals, split_intervals,
                                                   half_squares, cycle_cuts, run_powers, tile_words, nested_tiles, edited_tiles)
        if scan is not None:
            scan = replace(scan, groups=tuple(tuple(active_indices[j] for j in g) for g in scan.groups))
        if isinstance(best, (GridPlan, HoleGridPlan, BoundaryGridPlan, PairSignPlan, PointClassPlan, MatchedPairPlan,
                             CrossComponentPlan, ShoreOrbitPlan)):
            grid, states, separator = best, best.states, None
            route = grid.route
        elif best is not None:
            plans, states, crossing_rank = best
            relations = _crossing_relations(plans)
            assert len(relations) == crossing_rank
            equations = tuple(tuple(_combination(p.rows, part)
                                    for p, part in zip(plans, _fragments(plans, rel)))
                              for rel in relations)
            interface = Interface(tuple(tuple(active_indices[j] for j in g) for g in candidates), equations)
            route, separator = "interface", None
    info = (len(block_masks), len(rows), rank, route, states)
    if max_states is not None and states > max_states:
        return CountResult(None, *info, 0, separator, groups, interface, scan)

    if grid is not None:
        bias = grid.bias()
    else:
        bias = _interface_bias(plans, relations) if interface else prod(_bias(plan) for plan in plans)
    admitted = ((1 << rank) - (-bias if constant else bias)) // 2
    multiplicity = width - fixed.bit_count() - rank
    return CountResult(admitted << multiplicity, *info, states, separator, groups, interface, scan)


def count_anf(width, terms, fixed=0, values=0, *, max_states=None, split_components=True,
              split_interfaces=True, three_block_relations=True, response_groups=True, plane_covers=True,
              compressed_grids=True, grid_holes=True, grid_boundaries=True, pair_signs=True,
              point_classes=True, matched_pairs=True, cross_components=True, periodic_cycles=True,
              two_mark_cycles=True, shore_orbits=True, cycle_windows=True, cycle_intervals=True,
              split_intervals=True, half_squares=True, cycle_cuts=True, run_powers=True, tile_words=True, nested_tiles=True, edited_tiles=True):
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
                          max_states=max_states, split_components=split_components,
                          split_interfaces=split_interfaces, three_block_relations=three_block_relations,
                          response_groups=response_groups, plane_covers=plane_covers, compressed_grids=compressed_grids,
                          grid_holes=grid_holes, grid_boundaries=grid_boundaries, pair_signs=pair_signs,
                          point_classes=point_classes, matched_pairs=matched_pairs, cross_components=cross_components,
                          periodic_cycles=periodic_cycles, two_mark_cycles=two_mark_cycles, shore_orbits=shore_orbits,
                          cycle_windows=cycle_windows, cycle_intervals=cycle_intervals,
                          split_intervals=split_intervals, half_squares=half_squares, cycle_cuts=cycle_cuts,
                          run_powers=run_powers, tile_words=tile_words, nested_tiles=nested_tiles, edited_tiles=edited_tiles)
