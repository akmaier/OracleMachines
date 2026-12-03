from itertools import combinations, product
from random import Random
import unittest

from experiments import measure_cnf_palette_generators as cases

boundary = cases.boundary
generators = boundary.generators


def compile_scopes(width, edges):
    records = tuple((tuple(sorted(edge)), True, None) for edge in edges)
    explicit = boundary.FactorTable(width, records, 8 + sum(8 + len(s) for s, _, _ in records))
    return generators.compress_factors(explicit, cases.meter())


class ScopeGeneratorTests(unittest.TestCase):
    def test_every_binary_shore_triple_relation(self):
        edges = list(product(range(2), range(2, 4), range(4, 6)))
        for mask in range(256):
            selected = [edge for i, edge in enumerate(edges) if mask & (1 << i)]
            compact = compile_scopes(6, selected)
            # One representative per permutation of the three colors.
            for word in boundary.representatives(6):
                self.assertEqual(compact.point(word, cases.meter()), cases.permits(word, selected))

    def test_cyclic_hidden_shores_and_permuted_axis_names(self):
        for arity, m in [(3,2), (3,3), (3,6), (4,3), (6,2)]:
            rng = Random(arity*100 + m)
            rows = cases.scope_family(arity, m, 'cyclic', rng)
            for _ in range(5):
                perm = rng.sample(range(arity*m), arity*m)
                hidden = [tuple(sorted(perm[v] for v in edge)) for edge in rows]
                compact = compile_scopes(arity*m, hidden)
                self.assertIsInstance(compact.factors[0][2], generators.CyclicScopes)
                for colors in cases.make_queries(arity, m, rng):
                    word = [0] * len(colors)
                    for v, c in enumerate(colors):
                        word[perm[v]] = c
                    self.assertEqual(compact.point(word, cases.meter()), cases.permits(colors, rows))

    def test_arbitrary_pins_identify_scopes_across_different_shore_partitions(self):
        rows = cases.scope_family(3, 2, 'cyclic', Random(65))
        p = [4,1,2,5,0,3]
        rows = {tuple(sorted(p[v] for v in edge)) for edge in rows}
        table = compile_scopes(6, rows)
        for pin in combinations(range(6), 3):
            domains = [1 if v in pin else 7 for v in range(6)]
            self.assertEqual(table.with_relations(domains, [], cases.meter()), pin not in rows)

    def test_noncyclic_and_corrupted_fourth_coordinate(self):
        klein = cases.scope_family(3, 4, 'Klein four', Random(92))
        self.assertIsNone(generators.recover_cyclic(klein, 3, cases.meter()))
        # Change only a plane away from the recognition base. All rows still
        # describe a total function on the input coordinates.
        rows = cases.scope_family(4, 4, 'cyclic', Random(385))
        wrong = [(*row[:-1], 12 + ((row[-1]-12) ^ 1))
                 if row[0] in (1, 2) and row[1] in (5, 6) and row[2] == 9 else row for row in rows]
        audit = cases.meter()
        self.assertIsNone(generators.recover_cyclic(wrong, 4, audit))
        self.assertGreater(audit.counts['certify_zero_sum_scope'], 0)
        self.assertIsNone(generators.recover_cyclic(rows[:-1], 4, cases.meter()))
        self.assertIsNone(generators.recover_cyclic(rows[:-1] + [rows[0]], 4, cases.meter()))

    def test_product_keeps_other_factors_and_inactive_names(self):
        edges = list(product(range(2), range(2, 5)))
        local = boundary.OrbitTable(2, bytes([1]))  # equality
        records = tuple((s, True, None) for s in edges) + (((0,5),False,local),)
        explicit = boundary.FactorTable(7, records, 8 + 10*len(records) + local.words)
        compact = generators.compress_factors(explicit, cases.meter())
        self.assertIsInstance(compact.factors[0][2], generators.ScopeProducts)
        self.assertEqual(compact.factors[1], records[-1])
        for w in boundary.representatives(7):
            self.assertEqual(compact.point(w, cases.meter()), explicit.point(w, cases.meter()))
        rng = Random(481)
        for _ in range(60):
            domains = [rng.randrange(8) for _ in range(7)]
            relations = [(0, 5, rng.randrange(512)), (1, 6, rng.randrange(512))]
            self.assertEqual(compact.with_relations(domains, relations, cases.meter()),
                             explicit.with_relations(domains, relations, cases.meter()))

    def test_residue_rotation_across_word_boundary(self):
        m = 67
        cyclic = generators.CyclicScopes(m)
        for z in range(m):
            colors = [1]*m + [2]*(2*m)
            colors[65] = colors[m+66] = colors[2*m+z] = 0
            self.assertEqual(cyclic.point(colors, cases.meter()), (65+66+z) % m != 0)

    def test_optional_recognition_respects_storage_and_keeps_source_factors(self):
        edges = list(product(range(5), range(5, 10)))
        graph = boundary.ColorExterior(10, edges, range(10), cases.meter())
        explicit_setup = cases.meter()
        explicit = graph.compile_factors(explicit_setup)
        limits = type(cases.prior.LIMIT)(work=cases.prior.LIMIT.work, storage=explicit_setup.peak)
        limited = cases.indexed.Meter(limits=limits)
        result = graph.compile_generators(limited)
        self.assertEqual(result, explicit)
        self.assertLessEqual(limited.peak, limits.storage)
        self.assertEqual(limited.live, 512 + explicit.words)
