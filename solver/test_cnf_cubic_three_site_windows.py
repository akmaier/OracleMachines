from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_odd_inflation import inflate
from experiments.cnf_cubic_pair_mark_decoder import _lifted_cycle_orbits, reverse_complement
from experiments.cnf_cubic_three_site_windows import (
    adjacent_differences, displaced_bit, leading_differences, window_certificate,
)
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_three_site_windows import (
    ambiguous_history_witness, assemble, bits, constructed_case, displaced_order, displacement_identity,
    first_bit, inventory_identity, literal_differences, local_history_witness, reverse_windows, same_neighbor_witness,
)


class ThreeSiteWindowTests(TestCase):
    def test_inventory_survives_mixed_bulk_and_both_orientations(self):
        work = Work(None)
        p = 11
        for middle in product((0, 1), repeat=4):
            core = (1, 1)+middle+(1, 1)
            for family in ('inventory', 'equal flanks'):
                flank, blocks = constructed_case(p, family)
                root = assemble(core, flank, blocks)
                mate = assemble(core, *reverse_windows(flank, blocks))
                d = blocks.count((0, 0, 0))-blocks.count((1, 1, 1))
                for r in (1, 3):
                    delta = literal_differences(root, mate, r, work)
                    leading = leading_differences(1-sum(flank), d, r)
                    self.assertTrue(all((a-b) % (1 << (4*r)) == 0 for a, b in zip(delta, leading)))
                    for w in (root, mate, reverse_complement(root), reverse_complement(mate)):
                        cert = window_certificate(w, p, r, work, adjacent=True)
                        if cert:
                            self.assertEqual(cert.quartic_bit, first_bit(delta[0]))
                        if family == 'equal flanks':
                            self.assertEqual(cert.quartic_bit, 3*r)

    def test_declines_broken_bulk_and_unbalanced_connectors(self):
        p = 7
        work = Work(None)
        flank, blocks = constructed_case(p, 'inventory')
        root = assemble((1,)*4, flank, blocks)
        self.assertTrue(window_certificate(root, p, 1, work).every_outer_width)
        for i in (0, 1, p-1, p+2):
            altered = root[:i]+(1-root[i],)+root[i+1:]
            self.assertIsNone(window_certificate(altered, p, 1, work, adjacent=True))

    def test_adjacent_terms_and_outer_route(self):
        work = Work(None)
        p = 11
        flank = (1, 0)
        blocks = tuple(bits(s) for s in ('111', '101', '111', '010', '000', '000', '010', '101', '010', '101'))
        root = assemble((1,)*8, flank, blocks)
        mate = assemble((1,)*8, *reverse_windows(flank, blocks))
        for r in (1, 3, 5):
            direct = literal_differences(root, mate, r, work)
            self.assertEqual(adjacent_differences(flank, blocks, 8, r, work),
                             tuple(x % (1 << (32*r)) for x in direct))
            self.assertIsNone(window_certificate(root, p, r, work))
            window = window_certificate(root, p, r, work, adjacent=True)
            self.assertTrue(window.every_outer_width)
            self.assertEqual(window.quartic_bit, first_bit(direct[0]))
            child = interleave(inflate(root, r), bits('001011'))
            child = min(child, reverse_complement(child))
            path = 'experiments.cnf_cubic_pair_mark_decoder.'
            with (patch(path+'_observed_cycle_word', return_value=(1, child)),
                  patch(path+'width_forces_unique_carry', return_value=False),
                  patch(path+'separator_period', side_effect=AssertionError('unexpected fallback')),
                  patch(path+'window_certificate', wraps=window_certificate) as recognition):
                self.assertEqual(_lifted_cycle_orbits((), len(child)+1, work).representatives, (child,))
                recognition.assert_called_once()

    def test_49_pair_census_resolves_a_leading_tie_and_a_fixed_word(self):
        work = Work(None)
        flank, blocks = constructed_case(7, 'adjacent')
        root = assemble((1,)*4, flank, blocks)
        fixed = assemble((1,)*4, flank, (bits('000'),)*3+(bits('111'),)*3)
        for w in (root, fixed, reverse_complement(root), reverse_complement(fixed)):
            for r in (1, 3, 9):
                certificate = window_certificate(w, 7, r, work)
                self.assertIsNone(certificate.quartic_bit)
                self.assertTrue(certificate.every_outer_width)

    def test_neighbor_counts_do_not_determine_first_bit_or_general_orbit_count(self):
        cases = same_neighbor_witness()['cases']
        self.assertEqual([case['literal_bits']['3'] for case in cases], [115, 116])
        for p, k in ((11, 1), (17, 3), (29, 6)):
            self.assertEqual(local_history_witness(p, k)['band_orbits'], [1, 2])

    def test_displacement_transfer_and_its_spacing_boundary(self):
        self.assertEqual(len(displacement_identity()), 9)
        self.assertEqual(inventory_identity()['verified_identities_at_radices'], 78)
        self.assertEqual(ambiguous_history_witness(23, 1)['first_bits'], [87, 136])
        for near, far in ((0, 4), (2, 3), (2, 9), (3, 3)):
            blocks = tuple((b, b, b) for b in displaced_order(11, near, far))
            self.assertIsNone(displaced_bit(blocks, 23, Work(None)))
