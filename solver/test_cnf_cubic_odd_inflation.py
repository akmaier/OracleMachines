from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import word_runs
from experiments.cnf_cubic_odd_inflation import inflate, inflation_chart, visible_root_size
from experiments.cnf_cubic_pair_mark_decoder import (
    _band_from_counts, _checked_band_counts, _lifted_cycle_orbits, band_from_word,
    recover_pair_mark_band, reverse_complement,
)
from experiments.measure_cnf_cubic_inflated_parent_statistic import inflation_traces, pair_certificate
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_quartic_width_obstructions import signatures


class OddInflationTests(TestCase):
    def test_deflation_returns_the_whole_fiber_with_factor_withheld(self):
        work = Work(None)
        p = tuple(map(int, '01001110000'))
        roots = recover_pair_mark_band(band_from_word(p, -1, work), work)
        self.assertGreater(len(roots.representatives), 1)
        for r in (3, 5, 9, 15):
            w = inflate(p, r)
            self.assertEqual(visible_root_size(w, work), 12)
            band = band_from_word(w, -1, work)
            sign, z, t = _checked_band_counts(band, work)
            repeat, skew, crossings = inflation_chart(z, t, work)
            self.assertEqual(repeat, r)
            self.assertEqual(tuple(_band_from_counts(sign, skew, crossings)), band_from_word(p, -1, work))
            self.assertEqual(recover_pair_mark_band(band, work).representatives,
                             tuple(inflate(root, r) for root in roots.representatives))
        self.assertEqual(inflate(inflate(p, 3), 5), inflate(p, 15))

    def test_unrestricted_small_words_and_off_grid_edits(self):
        work = Work(None)
        for n in (6, 9, 12):
            fibers = {}
            for w in product((0, 1), repeat=n-1):
                fibers.setdefault(band_from_word(w, 1, work), set()).add(min(w, reverse_complement(w)))
            for band, expected in fibers.items():
                self.assertEqual(set(recover_pair_mark_band(band, work).representatives), expected)
                _, z, t = _checked_band_counts(band, work)
                chart = inflation_chart(z, t, work)
                if chart is not None:
                    r = chart[0]
                    for w in expected:
                        self.assertEqual(inflate(w[r-1::r], r), w)

    def test_packed_parent_statistic_and_visible_certificate(self):
        p, v = (tuple(map(int, s)) for s in ('01001110000', '01111011100'))
        work = Work(None)
        runs = word_runs(p, work)
        self.assertEqual(pair_certificate(12, runs, word_runs(v, work), work)['status'], 'certified')
        self.assertEqual(pair_certificate(12, runs, runs, work)['status'], 'identical center polynomial')
        for j in (0, 1, 5, 19):
            fg, t, u = inflation_traces(runs, j, work)
            w = inflate(p, 2*j+1)
            self.assertEqual((fg//(4**(len(w)+1)-1), t, u), signatures(w, work))
        w = interleave(inflate(p, 3), (0,)*14+(1,)*14)
        w = min(w, reverse_complement(w))
        path = 'experiments.cnf_cubic_pair_mark_decoder.'
        with patch(path+'_observed_cycle_word', return_value=(1, w)), \
                patch(path+'width_forces_unique_carry', return_value=False), \
                patch(path+'separator_period', side_effect=AssertionError('unexpected period fallback')):
            self.assertEqual(_lifted_cycle_orbits((), len(w)+1, work).representatives, (w,))
