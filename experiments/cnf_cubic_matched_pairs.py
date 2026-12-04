"""Count a signed clique with an independently verified matching to an independent set."""
from dataclasses import dataclass
from math import comb

from .cnf_cubic_complete_grid import _zero_weights
from .cnf_cubic_point_classes import normalized_pair_bias, pair_powers, pair_term


def matching_shores(neighbors, background):
    """The foreground clique has at least three points. Every outside degree is at most one."""
    full = (1 << len(neighbors)) - 1
    rows = (neighbors if background == 1 else
            [row ^ full ^ (1 << v) for v, row in enumerate(neighbors)])
    clique = sum(1 << v for v, row in enumerate(rows) if row.bit_count() >= 2)
    if clique.bit_count() < 3 or clique == full:
        return None
    independent = full ^ clique
    pairs = []
    for v, row in enumerate(rows):
        bit = 1 << v
        if bit & clique:
            cross = row & independent
            if (row & clique) != (clique ^ bit) or cross.bit_count() > 1:
                return None
            if cross:
                pairs.append((v, cross.bit_length()-1))
        elif row & independent:
            return None
    return (clique, tuple(pairs)) if pairs else None


@dataclass(frozen=True)
class PairLayer:
    outer: int
    slices: tuple
    # In batched layers each row stores the admissible range of inner-only counts.
    columns: tuple

    def weights(self):
        if self.columns:
            table = [[0] * len(col) for col in self.columns]
            for left_weight, both_choices, right_choices in self.slices:
                for both, both_weight in both_choices:
                    prefix = left_weight * both_weight
                    row, col = table[both], self.columns[both]
                    if col.step == 1:
                        for right, right_weight in right_choices:
                            row[right] += prefix*right_weight
                    else:
                        for right, right_weight in right_choices:
                            if right in col:
                                row[(right-col.start)//2] += prefix*right_weight
            for both, (row, col) in enumerate(zip(table, self.columns)):
                for right, weight in zip(col, row):
                    yield both, right, weight
        else:
            for left_weight, both_choices, right_choices in self.slices:
                for both, both_weight in both_choices:
                    prefix = left_weight * both_weight
                    for right, right_weight in right_choices:
                        yield both, right, prefix*right_weight


@dataclass(frozen=True)
class MatchedPairPlan:
    route = "matched_pair_weights"
    points: int
    clique: int
    pairs: tuple
    background: int
    outer_clique: bool
    layers: tuple
    free: tuple
    coefficients: int
    retained_coefficients: int
    profiles: int
    states: int
    common: int

    def bias(self):
        k, size = self.points, self.clique.bit_count()
        regular, flipped = pair_powers(k, self.background)
        edges = comb(size, 2) + len(self.pairs)

        def contribution(total, clique_zeros, both, single, weight):
            two = comb(clique_zeros, 2) + both
            one = clique_zeros*(size-clique_zeros) + single
            return pair_term(k, total, edges, one, two, weight, regular, flipped)

        scalar = 0
        for layer in self.layers:
            for both, right, weight in layer.weights():
                inner = both + right
                matched = layer.outer + inner
                single = matched - 2*both
                clique_zeros = layer.outer if self.outer_clique else inner
                if self.free:
                    for extra_clique, extra_total, extra_weight in self.free:
                        scalar += contribution(matched+extra_total, clique_zeros+extra_clique,
                                               both, single, weight*extra_weight)
                else:
                    scalar += contribution(matched, clique_zeros, both, single, weight)
        return normalized_pair_bias(k, scalar, self.common)


def _price_layer(m, x, pieces, eval_cost, inner_parity):
    """Compare direct slice evaluation and one accumulated table at this outer weight."""
    prefixes = sum(len(both) for _, both, _ in pieces)
    triples = sum(len(both)*len(right) for _, both, right in pieces)
    cost = prefixes + (1 + eval_cost)*triples
    count = triples
    columns = ()
    if len(pieces) > 1:
        cols = tuple(range(m-x+1) if inner_parity is None else
                     range((inner_parity-c) % 2, m-x+1, 2) for c in range(x+1))
        bins = sum(map(len, cols))
        # Strided rows test parity. Full rows directly index the destination.
        additions = triples
        if inner_parity is not None:
            additions = 0
            for _, both, right in pieces:
                even = sum(d % 2 == 0 for d, _ in right)
                additions += sum(even if (inner_parity-c) % 2 == 0 else len(right)-even for c, _ in both)
        tests = triples if inner_parity is not None else 0
        batch = prefixes + tests + additions + (1 + eval_cost)*bins
        if batch < cost:
            columns, count, cost = cols, bins, batch
    return PairLayer(x, tuple(pieces), columns), count, cost


def _oriented_plan(k, point_phase, common, clique, pairs, background, outer_clique, types, unmatched):
    # A row gives the signed multiplicity for each nonzero choice of zero-count.
    rows = {}

    def support(size, negative):
        key = size, negative
        if key not in rows:
            rows[key] = tuple((z, w) for z, w in enumerate(_zero_weights(size, negative)) if w)
        return rows[key]

    inner_sizes = (types[0]+types[1], types[2]+types[3])
    outer_negative = (types[1], types[3])
    free = ()
    if unmatched:
        groups = [unmatched & clique, unmatched & ~clique]
        left, right = [support(g.bit_count(), (g & point_phase).bit_count()) for g in groups]
        free = tuple((u, u+v, a*b) for u, a in left for v, b in right)

    positive, negative = [support(n, p) for n, p in zip(inner_sizes, outer_negative)]
    m = len(pairs)
    # Translating all pair phases by the same two bits can preserve their multiset.
    symmetries = [s for s in (1, 2, 3) if all(types[t] == types[t ^ s] for t in range(4))]
    by_outer = {}
    slices = 0
    for a, wa in positive:
        for b, wb in negative:
            x = a+b
            if 1 in symmetries and (m-x) % 2:
                continue
            both = support(x, b)
            right = support(m-x, inner_sizes[1]-b)
            by_outer.setdefault(x, []).append((wa*wb, both, right))
            slices += 1

    entries = sum(n+1 for n, _ in rows)
    retained = sum(map(len, rows.values()))
    work = entries + 2*slices + 2*len(free) + 3*(k+1) + 2
    eval_cost = 3 + (16 + (3 if free else 0))*max(1, len(free))
    profiles = 0
    layers = []
    for x, pieces in by_outer.items():
        parity = None
        if 2 in symmetries:
            parity = m % 2
        elif 3 in symmetries:
            parity = x % 2
        layer, count, cost = _price_layer(m, x, pieces, eval_cost, parity)
        layers.append(layer)
        profiles += count*max(1, len(free))
        work += cost
    return MatchedPairPlan(k, clique, pairs, background, outer_clique, tuple(layers), free,
                           entries, retained, profiles, work, common)


def matched_pair_plan(neighbors, point_phase, common):
    plans = []
    for background in (1, -1):
        chart = matching_shores(neighbors, background)
        if chart is not None:
            clique, pairs = chart
            types = [0]*4
            unmatched = (1 << len(neighbors))-1
            for a, b in pairs:
                types[((point_phase >> a) & 1) + 2*((point_phase >> b) & 1)] += 1
                unmatched ^= (1 << a) | (1 << b)
            plans.append(_oriented_plan(len(neighbors), point_phase, common, clique, pairs,
                                        background, True, types, unmatched))
            if types[1] != types[2]:
                types[1], types[2] = types[2], types[1]
                plans.append(_oriented_plan(len(neighbors), point_phase, common, clique, pairs,
                                            background, False, types, unmatched))
    return min(plans, key=lambda plan: plan.states, default=None)
