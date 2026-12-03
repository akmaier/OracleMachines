from random import Random
import unittest

from experiments import measure_cnf_palette_group as cases


class OrderedGroupTests(unittest.TestCase):
    def test_hidden_order_and_binding_reconstruct_every_row(self):
        for kind in ('S3', 'D4', 'Klein'):
            census = cases.order_trials(4, kind)
            self.assertEqual(census['trials'], 24)
            if kind == 'Klein':
                self.assertEqual(census['comparison_histogram'], {0: 24})
            else:
                self.assertEqual(census['different_oriented_presentations'], 8)
        self.assertEqual(cases.order_trials(5, 'S3', samples=5)['checked_rows_per_trial'], 1296)

    def test_minimum_distances_for_fixed_bindings(self):
        for b, kind, expected in [(4, 'S3', 108), (5, 'S3', 648), (4, 'D4', 192), (4, 'Klein', 0)]:
            distances = cases.order_distances(b, kind)
            self.assertEqual(min(distances['distances']), expected)

    def test_complete_table_and_nonassociative_controls(self):
        for kind in cases.CONTROLS:
            b = 3 if kind == 'Steiner loop' else 4
            rows = cases.scope_rows(b, kind, Random(19))
            meter = cases.prior.meter()
            self.assertIsNone(cases.ordered.recover(rows, b, meter))
            if kind == 'one changed':
                self.assertGreater(meter.counts['certify_ordered_product'], 0)
            if kind == 'twisted pair':
                # A nested operation with an invertible interface is still Latin
                # in every input and the output, including after any output choice.
                for axis in range(b):
                    projections = {row[:axis]+row[axis+1:] for row in rows}
                    self.assertEqual(len(projections), 6**(b-1))
        for kind, sizes in [('S3', [6, 6, 36]), ('twisted pair', [6, 18, 36])]:
            cuts = cases.four_shore_splits(kind, 84916)['splits']
            self.assertEqual(sorted(cut['distinct_completions'] for cut in cuts), sizes)

    def test_checked_signed_batch_fits_after_decoder_temporaries_expire(self):
        raw, names = cases.signed_fixture(5, 'S3', 84702)
        for scheme in cases.SCHEMES:
            setup = cases.prior.meter()
            profile = cases.previous.signed.compile_signed_nae(raw, setup, scheme=scheme)
            self.assertLessEqual(setup.peak, setup.limits.storage)
            self.assertEqual(setup.live, 512+profile.words)
            self.assertEqual(len(profile.table.factors), 1 if scheme=='group' else 1296)
            # A shore-coloring extends. Five identities with the same color conflict.
            units = tuple(row[0 if i < 6 else 1] for i, row in enumerate(names))
            ok, model = profile.answer(units, cases.prior.meter(profile.words), witness=True)
            self.assertTrue(ok and set(units) <= model and all(set(row) & model for row in raw))
            pins = tuple(names[i*6][0] for i in range(5))
            # Complete the probe so the rejected query has no free Boolean choices.
            units = pins + tuple(row[1] for i, row in enumerate(names) if i%6)
            self.assertEqual(profile.answer(units, cases.prior.meter(profile.words)), (False, None))

    def test_marked_core_exposes_group_query_path(self):
        b, m = 4, 6
        scopes = cases.scope_rows(b, 'S3', Random(58))
        size, edges = cases.prior.prior.hypergraph(b, m, scopes)
        roots = [(u, v, None, 273) for u, v in edges]
        roots += [(v, size+v, v, 0) for v in range(b*m)]
        core = cases.prior.boundary.compile_boundary_core(size+b*m, roots, 'group', cases.prior.meter())
        self.assertIsInstance(core.table.factors[0][2], cases.ordered.groups.GroupTable)
        for colors in cases.prior.make_queries(b, m, Random(96)):
            masks = [511 ^ (1 << (3*color)) for color in colors]
            self.assertEqual(core.decide(masks, cases.prior.meter()), cases.prior.permits(colors, scopes))
