from unittest import TestCase
from unittest.mock import patch

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import word_runs
from experiments.cnf_cubic_odd_inflation import inflate
from experiments.cnf_cubic_pair_mark_decoder import _lifted_cycle_orbits, reverse_complement
from experiments.cnf_cubic_three_site_windows import displacement_bit_index, displacement_coefficients, window_certificate
from experiments.measure_cnf_cubic_inflated_displacements import second_displacement_control, small_prime_proofs, words
from experiments.measure_cnf_cubic_inflated_parent_statistic import inflation_traces
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_three_site_windows import bits, displaced_order, first_bit, literal_differences


class InflatedDisplacementTests(TestCase):
    def test_close_middle_and_coincident_leading_terms(self):
        work = Work(None)
        p = 13
        n = p//2
        for i in range(n):
            for o in range(i+1, n):
                pair = words(p, displaced_order(n, i, o))
                for r in (1, 3):
                    delta = literal_differences(*pair, r, work)
                    junction = max(1, n-o-1)
                    y = 4**(r*(p-3))
                    base = y*4**(r*p*min(i, junction))
                    local = displacement_coefficients(i, junction, 1 << (r-1))
                    self.assertTrue(all((v-base*b) % (base*y) == 0 for v, b in zip(delta, local)))
                    for root in (*pair, reverse_complement(pair[0])):
                        certificate = window_certificate(root, p, r, work)
                        self.assertTrue(certificate.every_outer_width)
                        self.assertEqual(certificate.quartic_bit, first_bit(delta[0]))

    def test_compressed_precision_and_exact_cancellation(self):
        work = Work(None)
        enormous = 10**80+1
        with patch('experiments.cnf_cubic_three_site_windows.displacement_coefficients',
                   side_effect=AssertionError('unexpected construction of the inflation cap')):
            self.assertEqual(displacement_bit_index(23, 1, 5, enormous, work), 86*enormous+1)
        p, near, far, repeat = 149, 32, 34, 3
        pair = words(p, displaced_order(p//2, near, far))
        coef = displacement_coefficients(near, p//2-far-1, 4)[0]
        self.assertGreater(first_bit(coef), 2*repeat)
        a, b = [inflation_traces(word_runs(root, work), repeat//2, work)[1] for root in pair]
        self.assertEqual(displacement_bit_index(p, near, far, repeat, work), first_bit(a-b))

    def test_all_width_route_and_second_exception_boundary(self):
        p = 11
        for root in words(p, displaced_order(p//2, 2, 4)):
            child = interleave(inflate(root, 3), bits('001011'))
            child = min(child, reverse_complement(child))
            path = 'experiments.cnf_cubic_pair_mark_decoder.'
            with (patch(path+'_observed_cycle_word', return_value=(1, child)),
                  patch(path+'width_forces_unique_carry', return_value=False),
                  patch(path+'separator_period', side_effect=AssertionError('unnecessary fallback'))):
                result = _lifted_cycle_orbits((), len(child)+1, Work(None))
                self.assertEqual(result.representatives, (child,))
        self.assertEqual([x['lowest_degree'] for x in second_displacement_control()], [40, 38])

    def test_small_primes_have_certificates_for_all_inflations(self):
        rows = small_prime_proofs()
        self.assertEqual(sum(r['pairs'] for r in rows), 93)
        self.assertEqual(sum(r['finite_radices'] for r in rows), 188)
