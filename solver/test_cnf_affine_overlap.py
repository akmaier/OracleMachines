import unittest
from importlib.util import find_spec

from experiments.cnf_affine_overlap import analyze
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_affine_overlap import guarded_paths, scramble, triple_blocks


class AffineOverlapTest(unittest.TestCase):
    def test_feasible_pairs_with_no_feasible_triple(self):
        source = scramble(triple_blocks(4), 121)
        answer = analyze(source)
        self.assertEqual(answer['models'], 152)
        self.assertTrue(holds(source, answer['model']))
        self.assertIsNone(analyze(source, use_affine=False)['models'])
        self.assertEqual(len(analyze(triple_blocks(4, omit=True))['triple']), 3)

    def test_guarded_unsat_and_sat_counts(self):
        self.assertEqual(analyze(guarded_paths(3, True))['models'], 0)
        self.assertEqual(analyze(guarded_paths(3, False))['models'], 512)

    @unittest.skipUnless(find_spec('z3'), 'optional independent equivalence check')
    def test_guarded_relation_on_all_102_physical_variables(self):
        import z3
        t = 16
        x = z3.Bools(' '.join(f'x{i}' for i in range(1, 6*t + 7)))
        # Layout for this diagnostic only: three guards, then three blocks each
        # consisting of t free coordinates followed by t+1 complemented aliases.
        aliases = [v for group in range(3) for v in range(3 + group*(2*t+1) + t,
                                                            3 + (group+1)*(2*t+1))]
        expected = z3.And(*x[:3], *(z3.Not(x[i]) for i in aliases))
        for veto in (False, True):
            relation = z3.And([z3.Or([x[l-1] if l > 0 else z3.Not(x[-l-1]) for l in c])
                               for c in guarded_paths(t, veto)])
            solver = z3.Solver()
            solver.add(relation != (False if veto else expected))
            self.assertEqual(solver.check(), z3.unsat)

    def test_raw_counting_universe(self):
        source = [[20, 20], [20], [-99, 99]]
        answer = analyze(iter(iter(c) for c in source))
        self.assertEqual(answer['models'], 2)
        self.assertEqual(set(answer['model']), {20, 99})
        self.assertEqual(analyze([])['models'], 1)
        self.assertEqual(analyze([[1], [-1], [70, -70]])['models'], 0)
        self.assertEqual(analyze([[], [70, -70]])['models'], 0)
