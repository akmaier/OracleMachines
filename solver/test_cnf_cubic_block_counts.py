from itertools import combinations, product
from random import Random
from unittest import TestCase

from experiments.cnf_cubic_block_counts import (
    _bias, _excludes_short_relations, _overlap_groups, _plan, _plane_groups, _response_groups,
    _span, _three_block_scan, count_anf, count_products,
)
from experiments.cnf_palette_cyclic_minor import binary_basis
from experiments.cnf_cubic_plane_covers import cheapest_cover, cover_choices
from experiments.cnf_palette_trace_pairs import factor_binary_pair


def truth(width, blocks, constant):
    bits = []
    for label in range(1 << width):
        value = constant
        for rows, target in blocks:
            value ^= all((row & label).bit_count() % 2 == (target >> i) & 1
                         for i, row in enumerate(rows))
        bits.append(value)
    return bits


def truth_to_anf(bits, width):
    coefficients = bits.copy()
    for i in range(width):
        for mask in range(1 << width):
            if mask & (1 << i):
                coefficients[mask] ^= coefficients[mask ^ (1 << i)]
    return [mask for mask, value in enumerate(coefficients) if value]


class CubicBlockCounts(TestCase):
    def test_pair_signs_against_every_four_point_phase(self):
        from experiments.cnf_cubic_pair_signs import pair_sign_plan
        from experiments.cnf_cubic_point_classes import point_class_plan
        from experiments.measure_cnf_cubic_grid_holes import physical_reference

        k = 4
        pairs = list(combinations(range(k), 2))
        missing = [(1 << a) | (1 << b) for a, b in pairs]
        cells = [(j, v) for j, pair in enumerate(pairs) for v in range(k) if v not in pair]
        m = len(pairs)
        n = 3*len(cells) - m - k - 1
        for phase in range(1 << (1+k+m)):
            plan = pair_sign_plan(m, k, phase, missing)
            expected = physical_reference(m, k, cells, [0]*len(cells), phase, None)
            common = 0 if phase >> 1 else (1-2*(phase & 1)) << (k+m)
            classes = point_class_plan(k, phase >> (m+1), missing, (phase >> 1) & ((1 << m)-1), common)
            for candidate in (plan, classes):
                self.assertEqual(((1 << n) - candidate.bias()) // 2, expected)

    def test_matching_shores_against_all_six_point_graphs(self):
        from itertools import permutations
        from experiments.cnf_cubic_matched_pairs import matching_shores
        from experiments.cnf_cubic_point_classes import signed_neighbors

        k = 6
        pairs = list(combinations(range(k), 2))
        masks = [(1 << a) | (1 << b) for a, b in pairs]
        bits = {pair: 1 << j for j, pair in enumerate(pairs)}
        expected = {}
        for size in range(3, k):
            for clique in combinations(range(k), size):
                outside = set(range(k)) - set(clique)
                inside = sum(bits[pair] for pair in combinations(clique, 2))
                for n in range(1, min(size, len(outside))+1):
                    for left in combinations(clique, n):
                        for right in permutations(outside, n):
                            matching = tuple(zip(left, right))
                            signs = inside | sum(bits[tuple(sorted(pair))] for pair in matching)
                            expected[signs] = sum(1 << v for v in clique), matching
        for signs in range(1 << len(pairs)):
            rows = signed_neighbors(k, masks, signs)
            self.assertEqual(matching_shores(rows, 1), expected.get(signs))
            self.assertEqual(matching_shores(rows, -1), expected.get(signs ^ ((1 << len(pairs))-1)))

    def test_matching_phases_against_physical_projector(self):
        from experiments.cnf_cubic_matched_pairs import matched_pair_plan
        from experiments.cnf_cubic_point_classes import signed_neighbors
        from experiments.measure_cnf_cubic_grid_holes import physical_reference

        for left, right, matched in ((3, 3, 3), (3, 4, 2)):
            k = left+right
            pairs = list(combinations(range(k), 2))
            masks = [(1 << a) | (1 << b) for a, b in pairs]
            cells = [(j, v) for j, ab in enumerate(pairs) for v in range(k) if v not in ab]
            signs = sum(1 << j for j, (a, b) in enumerate(pairs) if b < left or (a < matched and b == left+a))
            width = 3*len(cells)-1-k-len(pairs)
            for pair_phase in (signs, signs ^ ((1 << len(pairs))-1)):
                rows = signed_neighbors(k, masks, pair_phase)
                for phase in range(1 << k):
                    twist = (pair_phase << 1) | (phase << (len(pairs)+1))
                    expected = physical_reference(len(pairs), k, cells, [0]*len(cells), twist, None)
                    plan = matched_pair_plan(rows, phase, 0)
                    self.assertEqual(((1 << width)-plan.bias())//2, expected)

    def test_batching_recovers_sixteen_point_phase_boundary(self):
        from experiments.cnf_cubic_matched_pairs import matched_pair_plan
        from experiments.cnf_cubic_point_classes import signed_neighbors
        from experiments.measure_cnf_cubic_pair_signs import enumerate_points

        h = 8
        k = 2*h
        pairs = list(combinations(range(k), 2))
        masks = [(1 << a) | (1 << b) for a, b in pairs]
        signs = sum(1 << j for j, (a, b) in enumerate(pairs) if b < h or b == h+a)
        rows = signed_neighbors(k, masks, signs)
        width = 3*len(pairs)*(k-2)-len(pairs)-k-1
        for types, cost in (((0, 1, 1, 1, 1, 2, 2, 3), 4005), ((0, 0, 1, 1, 2, 2, 3, 3), 1277)):
            phase = sum(((t & 1) << i) | ((t >> 1) << (h+i)) for i, t in enumerate(types))
            plan = matched_pair_plan(rows, phase, 0)
            self.assertEqual(plan.states, cost)
            self.assertTrue(any(layer.columns for layer in plan.layers))
            expected = enumerate_points(k, masks, phase, signs, 0)[0]
            self.assertEqual(((1 << width)-plan.bias())//2, expected)

    def test_recovered_matching_budget_and_lifting(self):
        from experiments.measure_cnf_cubic_pair_signs import pair_fixture
        from experiments.measure_cnf_cubic_point_classes import paired_reference

        h = 4
        edges = set(combinations(range(h), 2)) | {(v, h+v) for v in range(h)}
        f = pair_fixture(2*h, edges, False, 0, 0, 19, transpose=True)
        expected, _ = paired_reference(h)
        fit = count_products(f.width, f.blocks, max_states=4096)
        self.assertEqual((fit.count, fit.route), (expected, "matched_pair_weights"))
        cost = fit.states_visited
        miss = count_products(f.width, f.blocks, max_states=cost-1)
        self.assertEqual((miss.count, miss.states_needed, miss.states_visited), (None, cost, 0))
        pin = 1 << f.width
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        fixed = count_products(f.width+2, lifted, pin, pin, constant=1, max_states=cost)
        self.assertEqual((fixed.count, fixed.route, fixed.states_visited), (2*((1 << f.width)-expected), fit.route, cost))

    def test_twin_classes_match_every_point_transposition(self):
        from experiments.cnf_cubic_point_classes import twin_classes

        k = 5
        pairs = list(combinations(range(k), 2))
        for signs in range(1 << len(pairs)):
            rows = [0]*k
            for j, (u, v) in enumerate(pairs):
                if signs & (1 << j):
                    rows[u] |= 1 << v
                    rows[v] |= 1 << u
            classes = twin_classes(rows)
            self.assertEqual(sum(group.bit_count() for group in classes), k)
            for u, v in pairs:
                swap_preserves_edges = all(((rows[u] ^ rows[v]) & (1 << w)) == 0
                                           for w in range(k) if w != u and w != v)
                same = any(group & (1 << u) and group & (1 << v) for group in classes)
                self.assertEqual(same, swap_preserves_edges)

    def test_dense_point_class_route_budget_and_pins(self):
        from experiments.measure_cnf_cubic_grid_holes import physical_reference
        from experiments.measure_cnf_cubic_pair_signs import pair_fixture

        k = 8
        edges = set(combinations(range(4), 2))
        f = pair_fixture(k, edges, False, 85, 1, 23, transpose=True)
        answer = physical_reference(28, k, f.reference_cells, f.reference_targets, f.reference_side, None)
        fit = count_products(f.width, f.blocks, max_states=237)
        self.assertEqual((fit.route, fit.count, fit.states_visited), ("point_class_weights", answer, 237))
        miss = count_products(f.width, f.blocks, max_states=236)
        self.assertEqual((miss.count, miss.states_needed, miss.states_visited), (None, 237, 0))
        self.assertIsNone(count_products(f.width, f.blocks, max_states=4096, point_classes=False).count)
        pin = 1 << f.width
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        fixed = count_products(f.width+2, lifted, pin, pin, constant=1, max_states=237)
        self.assertEqual((fixed.count, fixed.route), (2*((1 << f.width)-answer), fit.route))

    def test_pair_sign_budget_pins_and_same_degree_impostor(self):
        from experiments.cnf_cubic_pair_signs import pair_incidence, pair_sign_plan
        from experiments.measure_cnf_cubic_grid_holes import physical_reference
        from experiments.measure_cnf_cubic_response_planes import encode

        k = 8
        pairs = list(combinations(range(k), 2))
        m = len(pairs)
        negative = sum(1 << j for j, (a, b) in enumerate(pairs) if b != a+1)
        phase = (negative << 1) | (85 << (m+1))
        missing = [(1 << a) | (1 << b) for a, b in pairs]
        plan = pair_sign_plan(m, k, phase, missing)
        self.assertEqual((plan.background, plan.exceptions), (-1, k-1))
        cells = [(j, v) for j, pair in enumerate(pairs) for v in range(k) if v not in pair]
        checks = [(1, 2 << j, 2 << (m+v)) for j, v in cells]
        targets = [0]*len(cells)
        n, blocks, _ = encode(checks, targets, phase, 5119)
        expected = physical_reference(m, k, cells, targets, phase, None)
        fit = count_products(n, blocks, max_states=4096)
        self.assertEqual((fit.count, fit.route), (expected, "pair_sign_weights"))
        cost = fit.states_visited
        below = count_products(n, blocks, max_states=cost-1)
        self.assertEqual((below.count, below.states_needed, below.states_visited), (None, cost, 0))
        pin = 1 << n
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in blocks]
        fixed = count_products(n+2, lifted, pin, pin, constant=1, max_states=cost)
        self.assertEqual((fixed.count, fixed.states_visited), (2*((1 << n)-expected), cost))
        missing[pairs.index((0, 1))] = missing[pairs.index((0, 2))]
        missing[pairs.index((2, 3))] = missing[pairs.index((1, 3))]
        self.assertIsNone(pair_incidence(m, k, phase, missing))
        self.assertIsNone(pair_sign_plan(m, k, phase, missing, point_classes=True))

    def test_missing_graph_messages_against_literal_characters(self):
        from experiments.cnf_cubic_grid_boundaries import boundary_grid_plan

        # A path with free vertices, a cycle, and two independent components.
        for r, c, missing in ((4, 3, (3, 2, 0, 0)), (3, 3, (3, 6, 5)), (4, 4, (3, 2, 12, 8))):
            cells = [(i, j) for i in range(r) for j in range(c) if not (missing[i] >> j) & 1]
            dimension = 1 + r + c
            weights = []
            for label in range(1 << dimension):
                zero = sum(label & (1 | (2 << i) | (2 << (r+j))) == 0 for i, j in cells)
                weights.append((-3)**zero * (-2)**len(cells))
            for phase in range(1 << dimension):
                expected = sum((-1)**((label & phase).bit_count()) * w for label, w in enumerate(weights))
                plan = boundary_grid_plan(r, c, phase, missing)
                self.assertEqual(plan.bias() << dimension, expected)

    def test_missing_path_budget_and_subdivided_clique(self):
        from experiments.cnf_cubic_grid_boundaries import boundary_grid_plan
        from experiments.measure_cnf_cubic_grid_holes import fixture

        holes = {(0, 0), (0, 1), (1, 1)}
        n, blocks, _, _, expected, _, _ = fixture(8, 8, holes, None, 2, 5119, False, False)
        old = count_products(n, blocks, max_states=4096, grid_boundaries=False)
        self.assertEqual((old.count, old.states_needed), (None, 8704))
        fit = count_products(n, blocks, max_states=4096)
        self.assertEqual((fit.count, fit.route), (expected, "grid_boundary_weights"))
        cost = fit.states_visited
        below = count_products(n, blocks, max_states=cost-1)
        self.assertEqual((below.count, below.states_needed, below.states_visited), (None, cost, 0))
        pin = 1 << n
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in blocks]
        fixed = count_products(n+2, lifted, pin, pin, constant=1, max_states=cost)
        self.assertEqual((fixed.count, fixed.states_visited), (2*((1 << n) - expected), cost))
        subdivision = tuple((1 << i) | (1 << j) for i, j in combinations(range(4), 2))
        self.assertIsNone(boundary_grid_plan(6, 4, 0, subdivision))

    def test_truncated_convolution_prices(self):
        from experiments.cnf_cubic_grid_boundaries import _join_cost
        for a, b, c in product(range(5), repeat=3):
            for limit in range(9):
                taps = sum(i+j <= limit for i in range(a+1) for j in range(b+1))
                taps += sum(i+j <= limit for i in range(a+b+1) for j in range(c+1))
                self.assertEqual(_join_cost((a, b, c), limit), taps)

    def test_missing_rectangles_against_every_affine_phase(self):
        from experiments.cnf_cubic_grid_holes import hole_grid_plan

        for r, c, holes in (
            (3, 3, [(1, 4), (2, 1), (4, 2)]),
            (4, 5, [(3, 1), (4, 6)]),
            (5, 4, [(3, 3), (12, 4)]),
        ):
            cells = [(1 << i, 1 << j) for i in range(r) for j in range(c)
                     if not any(left & (1 << i) and right & (1 << j) for left, right in holes)]
            size = 1 << (1 + r + c)
            spectrum = []
            for word in range(size):
                zero_cells = sum(not (word & 1 or (word >> 1) & row or (word >> (1 + r)) & col)
                                 for row, col in cells)
                spectrum.append((-2)**len(cells) * (-3)**zero_cells)
            # Transform the literal cell weights, yielding one answer for every sign pattern.
            span = 1
            while span < size:
                for start in range(0, size, 2 * span):
                    for j in range(start, start + span):
                        a, b = spectrum[j], spectrum[j + span]
                        spectrum[j], spectrum[j + span] = a + b, a - b
                span *= 2
            for phase, total in enumerate(spectrum):
                self.assertEqual(hole_grid_plan(r, c, phase, holes).bias() * size, total)

    def test_matching_holes_at_budget_with_pins_and_a_free_bit(self):
        from experiments.measure_cnf_cubic_plane_covers import grid_system

        n, blocks, _, _, expected, _ = grid_system([(8, 8)], "holes", 0, 9, 5119)
        capped = count_products(n, blocks, max_states=4096, grid_holes=False)
        self.assertEqual((capped.count, capped.states_needed), (None, 8704))
        fit = count_products(n, blocks, max_states=4096)
        self.assertEqual((fit.count, fit.route, fit.states_visited), (expected, "grid_hole_weights", 316))
        below = count_products(n, blocks, max_states=315)
        self.assertEqual((below.count, below.states_needed, below.states_visited), (None, 316, 0))
        pin = 1 << n
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in blocks]
        fixed = count_products(n + 2, lifted, pin, pin, constant=1, max_states=316)
        self.assertEqual((fixed.count, fixed.states_visited), (2 * ((1 << n) - expected), 316))

    def test_complete_grid_weights_in_physical_coordinates(self):
        from experiments.measure_cnf_cubic_plane_covers import grid_system
        for side in range(32):
            n, blocks, *_ = grid_system([(2, 2)], "complete", 0, side, 1741)
            expected = sum(truth(n, blocks, 0))
            fit = count_products(n+1, blocks)
            self.assertEqual(fit.count, 2*expected)
        for pattern, marked in (("holes", 0), ("complete", 3)):
            n, blocks, *_ = grid_system([(8, 4)], pattern, marked, 9, 5119)
            self.assertNotEqual(count_products(n, blocks, max_states=4096).route, "grid_weights")
        n, blocks, _, _, expected, _ = grid_system([(8, 8)], "complete", 0, 9, 5119)
        fit = count_products(n, blocks, max_states=109)
        self.assertEqual((fit.count, fit.states_visited, fit.route), (expected, 109, "grid_weights"))
        below = count_products(n, blocks, max_states=108)
        self.assertEqual((below.count, below.states_needed, below.states_visited), (None, 109, 0))
        pin = 1 << n
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in blocks]
        fixed = count_products(n+1, lifted, pin, pin, constant=1, max_states=109)
        self.assertEqual((fixed.count, fixed.route), ((1 << n) - expected, "grid_weights"))

    def test_plane_cover_choices_and_pricing_against_all_subsets(self):
        rng = Random(44417)
        bank = list(combinations(range(6), 2)) + list(combinations(range(6), 3))
        fixed_cases = [
            [(0, 1, 2), (3, 4, 5), (0, 3), (1, 4), (2, 5)],
            [(0, 1), (2, 3), (0, 2), (1, 3), (4, 5)],
        ]
        for supports in fixed_cases + [rng.sample(bank, rng.randrange(3, 11)) for _ in range(500)]:
            masks = [sum(1 << j for j in g) for g in supports]
            actual = set()
            for idx in range(1 << len(masks)):
                covered = 0
                groups = []
                for i, mask in enumerate(masks):
                    if idx & (1 << i):
                        if covered & mask:
                            break
                        groups.append(supports[i])
                        covered |= mask
                else:
                    if covered == 63:
                        actual.add(tuple(sorted(groups)))
            fit = cover_choices(6, supports)
            if fit.status == "unresolved":
                self.assertIsNone(fit.cover_count)
                continue
            self.assertEqual(fit.cover_count, len(actual))
            if actual:
                options = {tuple(sorted(g for choice in orientation for g in choice))
                           for orientation in product(*fit.alternatives)}
                self.assertEqual(options, actual)
                prices = {g: (rng.randrange(1, 5), rng.randrange(1, 20)) for g in supports}
                costs = {p: (1 + sum(prices[g][1] for g in p)) << sum(prices[g][0] for g in p) for p in actual}
                best = min(costs.values())
                priced = cheapest_cover(fit, prices.__getitem__, 0)
                self.assertEqual((costs[priced.groups], priced.states), (best, best))
                self.assertEqual(priced.optimal_covers, sum(c == best for c in costs.values()))

    def test_plane_cover_price_at_cap_and_under_transposition(self):
        from experiments.measure_cnf_cubic_plane_covers import grid_system, canonical
        from experiments.measure_cnf_cubic_short_relations import membership
        for shape in ((8, 4), (4, 8)):
            n, blocks, rows, cols, expected, _ = grid_system([shape], "complete", 0, 9, 5119)
            fit = count_products(n, blocks, max_states=544, compressed_grids=False)
            self.assertEqual((fit.count, fit.states_visited), (expected, 544))
            self.assertEqual(canonical(fit.interface.groups), canonical(membership(rows if shape[0] == 8 else cols)))
            below = count_products(n, blocks, max_states=543, compressed_grids=False)
            self.assertEqual((below.count, below.states_needed, below.states_visited), (None, 544, 0))
            old = count_products(n, blocks, max_states=544, plane_covers=False)
            self.assertEqual((old.count, old.states_needed), (None, 8192))

    def test_all_partial_assignments(self):
        rng = Random(124504)
        routes = set()
        for width in range(7):
            for block_count in (0, 1, 2, 4, 7):
                blocks = []
                for _ in range(block_count):
                    rows = tuple(rng.randrange(1 << width) for _ in range(rng.randrange(4)))
                    blocks.append((rows, rng.randrange(1 << len(rows))))
                constant = rng.randrange(2)
                bits = truth(width, blocks, constant)
                terms = truth_to_anf(bits, width)
                for digits in product(range(3), repeat=width):
                    fixed = sum(1 << i for i, d in enumerate(digits) if d)
                    values = sum(1 << i for i, d in enumerate(digits) if d == 2)
                    expected = sum(b for x, b in enumerate(bits) if x & fixed == values)
                    result = count_products(width, blocks, fixed, values, constant=constant)
                    routes.add(result.route)
                    self.assertEqual(result.count, expected)
                    self.assertEqual(count_anf(width, [*terms, 0, 0], fixed, values).count, expected)
        self.assertTrue({"characters", "image"} <= routes)

    def test_shared_noncoordinate_parity_and_affine_signs(self):
        # 3 is in each block span, including the last one through 9 ^ 10.
        blocks = [((3, 4), 1), ((3, 16), 0), ((9, 10), 3), ((32,), 1)]
        for constant in (0, 1):
            bits = truth(6, blocks, constant)
            for fixed in range(64):
                values = fixed & 27
                expected = sum(b for x, b in enumerate(bits) if x & fixed == values)
                result = count_products(6, blocks, fixed, values, constant=constant)
                self.assertEqual(result.count, expected)
                if fixed == 0:
                    self.assertEqual((result.separator, result.states_visited), (3, 2))
                    self.assertEqual(count_products(6, blocks, max_states=1).states_visited, 0)

    def test_hidden_factors_extracted_by_existing_solver(self):
        blocks = [((3, 5, 9), 2), ((24, 48, 32), 5)]
        bits = truth(6, blocks, 0)
        fit = factor_binary_pair(6, truth_to_anf(bits, 6))
        self.assertIsNotNone(fit)
        for fixed in range(64):
            values = fixed & 37
            expected, label = fit.completion(fixed, values)
            self.assertEqual(count_products(6, fit.products, fixed, values).count, expected)
            if expected:
                self.assertEqual(bits[label], 1)
                self.assertEqual(label & fixed, values)

    def test_coupling_and_state_budget(self):
        blocks = [((1, 2, 4), 7), ((9, 16, 32), 7)]
        result = count_products(6, blocks, fixed=8, max_states=1)
        self.assertIsNone(result.count)
        self.assertEqual((result.coupling_rank, result.states_needed, result.states_visited), (1, 2, 0))
        self.assertEqual(count_products(6, blocks, fixed=8, max_states=2).count, 6)
        # Pinning conflicting equations kills the second block before computing the interface.
        bad = ((8, 8), 1)
        self.assertEqual(count_products(6, [blocks[0], bad], fixed=8).count, 4)
        self.assertEqual(count_products(0, [((), 0)]).count, 1)
        self.assertEqual(count_products(0, []).count, 0)
        self.assertEqual(count_products(400, [((1, 2, 4), 7)]).count, 1 << 397)

    def test_invalid_queries(self):
        for args in ((2, [((4,), 0)]), (2, [((1,), 2)]), (2, [((1,) * 4, 1)]),
                     (2, [], 4, 0), (2, [], 0, 1), (-1, [])):
            with self.assertRaises(ValueError):
                count_products(*args)
        with self.assertRaises(ValueError):
            count_products(1, [], max_states=-1)
        for terms in ([-1], [16], [15]):
            with self.assertRaises(ValueError):
                count_anf(4, terms)

    def test_components_against_all_cartesian_cuts_of_observed_labels(self):
        rng = Random(124506)
        for _ in range(250):
            width = 6
            blocks = []
            for _ in range(rng.randrange(1, 8)):
                rows = tuple(rng.randrange(64) for _ in range(rng.randrange(4)))
                blocks.append((rows, rng.randrange(1 << len(rows))))
            fixed = rng.randrange(64)
            values = fixed & rng.randrange(64)
            points = [x for x in range(64) if x & fixed == values]
            columns = {}
            for j, (rows, target) in enumerate(blocks):
                labels = [sum(((x & m).bit_count() % 2) << i for i, m in enumerate(rows))
                          for x in points]
                if target in labels and len(set(labels)) > 1:
                    columns[j] = labels
            ids = list(columns)
            tuples = set(zip(*columns.values())) if columns else {()}
            together = {i: set(ids) for i in ids}
            for mask in range(1 << len(ids)):
                left = [j for j in range(len(ids)) if mask & (1 << j)]
                right = [j for j in range(len(ids)) if not mask & (1 << j)]
                left_size = len({tuple(row[j] for j in left) for row in tuples})
                right_size = len({tuple(row[j] for j in right) for row in tuples})
                if left_size * right_size == len(tuples):
                    for j in left:
                        together[ids[j]].difference_update(ids[k] for k in right)
            expected = {frozenset(g) for g in together.values()}
            result = count_products(width, blocks, fixed, values)
            self.assertEqual({frozenset(g) for g in result.groups}, expected)
            physical = truth(width, blocks, 0)
            self.assertEqual(result.count, sum(physical[x] for x in points))

    def test_many_way_relation_and_total_state_cap(self):
        # All pairwise intersections of these first three lines are zero.
        blocks = [((3,), 1), ((5,), 0), ((6,), 1), ((16,), 0)]
        self.assertEqual(count_products(5, blocks).groups, ((0, 1, 2), (3,)))
        # Four independently coupled pairs. Eight total states, two per group.
        blocks = []
        for j in range(4):
            a, b, c = (1 << (3 * j + i) for i in range(3))
            blocks.extend([((a, b), 3), ((a, c), 3)])
        low = count_products(12, blocks, max_states=7)
        self.assertEqual((low.count, low.states_needed, low.states_visited), (None, 8, 0))
        result = count_products(12, blocks, max_states=8)
        self.assertEqual((result.route, result.states_visited), ("components", 8))
        self.assertEqual(result.count, sum(truth(12, blocks, 0)))
        self.assertIsNone(count_products(12, blocks, max_states=8, split_components=False).count)

    def test_all_twists_for_each_local_counter(self):
        cases = [
            ([3, 5, 6, 16], [3, 12], "characters"),
            ([1, 2, 1, 2, 1, 2], [3, 12, 48], "image"),
            ([1, 2, 1, 4, 1, 8, 1, 16], [3, 12, 48, 192], "shared_parity"),
        ]
        for rows, masks, route in cases:
            labels = {sum(((x & m).bit_count() & 1) << j for j, m in enumerate(rows))
                      for x in range(1 << max(m.bit_length() for m in rows))}
            for target in (0, 3, 57 & ((1 << len(rows)) - 1)):
                plan = _plan(rows, masks, target, binary_basis(rows), True)
                self.assertEqual(plan.route, route)
                signs = {x: (-1) ** sum((x ^ target) & m == 0 for m in masks) for x in labels}
                for twist in range(1 << len(rows)):
                    expected = sum(sign * (-1) ** ((x & twist).bit_count() & 1)
                                   for x, sign in signs.items())
                    self.assertEqual(_bias(plan, twist), expected)

    def test_interface_budget_and_supplied_partition(self):
        # Three private directions sum to zero. A different direction is shared inside each pair.
        blocks = []
        for j, linked in enumerate((1, 2, 3)):
            shared, private = 1 << (j + 2), 1 << (j + 5)
            blocks.extend([((shared, linked), 2), ((shared, private), 1)])
        expected = sum(truth(8, blocks, 0))
        low = count_products(8, blocks, max_states=13)
        self.assertEqual((low.count, low.states_visited, low.states_needed), (None, 0, 14))
        found = count_products(8, blocks, max_states=14)
        self.assertEqual((found.count, found.route, found.states_visited), (expected, "interface", 14))
        self.assertEqual(found.interface.equations, ((1, 2, 3),))
        self.assertEqual(found.interface.groups, ((0, 1), (2, 3), (4, 5)))
        # Constant and impossible blocks can share a supplied cell and drop out under conditioning.
        extra = blocks + [((256,), 0), ((256,), 1)]
        hint = [(0, 1), (2, 3), (4, 5), (6, 7)]
        fit = count_products(9, extra, fixed=256, constant=1, partition=hint)
        self.assertEqual(fit.count, expected)
        for bad in ([(0,)], [(0, 1), (1, 2)], [tuple(range(7))]):
            with self.assertRaises(ValueError):
                count_products(8, blocks, partition=bad)

    def test_projected_three_block_scan_against_full_span_search(self):
        rng = Random(124510)
        for _ in range(250):
            spaces, rows, masks = [], [], []
            for _ in range(rng.randrange(3, 10)):
                dimension = rng.randrange(1, 4)
                basis = []
                space = {0}
                while len(basis) < dimension:
                    value = rng.randrange(1, 128)
                    if value not in space:
                        basis.append(value)
                        space |= {v ^ value for v in space}
                masks.append(((1 << dimension) - 1) << len(rows))
                rows.extend(basis)
                spaces.append(space - {0})
            whole = _plan(rows, masks, 0, binary_basis(rows), False)
            scan = _three_block_scan(whole, _overlap_groups(rows, masks))
            edges = []
            for i, j in combinations(range(len(spaces)), 2):
                if spaces[i] & spaces[j]:
                    edges.append({i, j})
            for i, j, k in combinations(range(len(spaces)), 3):
                if any(a ^ b in spaces[k] for a in spaces[i] for b in spaces[j]):
                    edges.append({i, j, k})
            components = [{i} for i in range(len(spaces))]
            for edge in edges:
                joined = set.union(edge, *(c for c in components if c & edge))
                components = [c for c in components if not c & edge] + [joined]
            self.assertEqual(set(map(frozenset, scan.groups)), set(map(frozenset, components)))

    def test_ternary_groups_and_exact_state_boundary(self):
        # A long relation among the four ports crosses four separate ternary circuits.
        blocks = [((), 0)]
        for i, port in enumerate((256, 512, 1024, 1792)):
            a, b = 1 << (2 * i), 2 << (2 * i)
            blocks.extend([((a, port), 2), ((b,), 0), ((a ^ b,), 1)])
        expected = sum(truth(11, blocks, 0))
        old = count_products(11, blocks, max_states=18, three_block_relations=False, response_groups=False)
        self.assertEqual((old.count, old.states_needed), (None, 32))
        limited = count_products(11, blocks, max_states=17)
        self.assertEqual((limited.count, limited.states_needed, limited.states_visited), (None, 18, 0))
        fit = count_products(11, blocks, max_states=18)
        self.assertEqual(fit.count, expected)
        self.assertEqual(fit.interface.groups, tuple((i, i + 1, i + 2) for i in range(1, 13, 3)))
        self.assertEqual(fit.three_block_scan.groups, fit.interface.groups)
        self.assertEqual(fit.three_block_scan.bridging_triples, 4)

    def test_response_spaces_against_subspace_definitions(self):
        rng = Random(3173)
        for _ in range(250):
            spaces = []
            for _ in range(rng.randrange(1, 11)):
                basis = binary_basis(rng.randrange(16) for _ in range(rng.randrange(4)))
                spaces.append(tuple(sorted(v for v in _span([v for v, _ in basis.values()]) if v)))
            distinct = set(map(frozenset, spaces))
            minimal = {s for s in distinct if s and not any(t and t < s for t in distinct)}
            assignments = {}
            for i, space in enumerate(spaces):
                matches = [t for t in minimal if t.issubset(space)]
                if len(matches) > 1:
                    self.assertIsNone(_response_groups(spaces))
                    break
                assignments.setdefault(matches[0] if matches else (), []).append(i)
            else:
                self.assertEqual(_response_groups(spaces), tuple(map(tuple, assignments.values())))

            components = [{i} for i in range(len(spaces))]
            for i, j in combinations(range(len(spaces)), 2):
                if len(set(spaces[i]).intersection(spaces[j])) >= 3:
                    connected = [c for c in components if i in c or j in c]
                    components = [c for c in components if c not in connected] + [set.union(*connected)]
            self.assertEqual(set(map(frozenset, _plane_groups(spaces))), set(map(frozenset, components)))
            if _excludes_short_relations(spaces, 4):
                for dependency in range(1, 16):
                    touched = sum(any((dependency & v).bit_count() & 1 for v in s) for s in spaces)
                    self.assertGreaterEqual(touched, 4)

    def test_hidden_planes_and_state_boundary(self):
        from experiments.measure_cnf_cubic_response_planes import fixture
        from experiments.measure_cnf_cubic_short_relations import membership
        n, blocks, owners, _, expected = fixture(4, 4, "covered", 2, 2, 5119)
        affordable = count_products(n, blocks, max_states=68)
        self.assertEqual((affordable.count, affordable.states_visited), (expected, 68))
        self.assertEqual(affordable.interface.groups, membership(owners))
        self.assertIsNone(affordable.three_block_scan)
        limited = count_products(n, blocks, max_states=67)
        self.assertEqual((limited.count, limited.states_needed, limited.states_visited), (None, 68, 0))
        baseline = count_products(n, blocks, max_states=68, response_groups=False)
        self.assertEqual((baseline.count, baseline.states_needed), (None, 1024))
