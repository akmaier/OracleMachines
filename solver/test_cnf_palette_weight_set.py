from itertools import product
import unittest

from experiments import measure_cnf_palette_weight_set as cases


class WeightSetTests(unittest.TestCase):
    def test_all_omitted_roles_and_canonical_profile(self):
        examples = [(5, 6, set(range(6))), (5, 9, {5})]
        for k, profile, roles in examples:
            table = [(profile >> x.bit_count()) & 1 for x in range(1 << k)]
            found = list(cases.weight_set.descriptions(table, k, cases.single.meter()))
            self.assertEqual({row[0] for row in found}, roles)
            self.assertEqual({row[2] for row in found}, {cases.weight_set.canonical(profile, k)[0]})

    def test_shuffled_relation_membership_and_edits(self):
        k = 3
        rows, original = cases.fixture(k, 3, 28731)
        names, law = cases.weight_set.recover(rows, k+1, cases.single.meter())
        edges = set(rows)
        for choices in product(range(4), repeat=k+1):
            pinned = {original[4*i+x] for i,x in enumerate(choices)}
            colors = [0 if v in pinned else 1 + (v in original[-4:]) for v in names]
            self.assertEqual(law.point(colors, cases.single.meter()), tuple(sorted(pinned)) not in edges)
        for k, kind in [(4, 'one row'), (5, 'asymmetric edit')]:
            rows, _ = cases.fixture(k, kind, 28731)
            self.assertIsNone(cases.weight_set.recover(rows, k+1, cases.single.meter()))

    def test_multiple_weights_crossing_word_boundary(self):
        k = 130
        selected = {0, 3, 63, 64, 65, 110}
        law = cases.weight_set.WeightSet(k, sum(1 << w for w in selected))
        for weight in (*sorted(selected), 1, 62, 66, 111, 130):
            data = [2]*weight + [0]*(k-weight)
            for output in range(4):
                colors = [0 if v == x else 1 + (i == k)
                          for i,x in enumerate([*data, output]) for v in range(4)]
                self.assertEqual(law.point(colors, cases.single.meter()),
                                 output != 2*(weight%2) + (weight in selected))

    def test_cut_signatures_against_all_labeled_continuations(self):
        k = 4
        for mask in range(1 << (k+1)):
            cuts = [0]
            for s in range(1, k):
                signatures = set()
                suffixes = list(product(range(4), repeat=k-s))
                for prefix in product(range(4), repeat=s):
                    signature = []
                    for suffix in suffixes:
                        digits = prefix + suffix
                        w = sum(d//2 for d in digits)
                        low = sum(d%2 for d in digits)%2
                        signature.append(2*(w%2) + (low ^ ((mask >> w) & 1)))
                    signatures.add(tuple(signature))
                cuts.append(len(signatures))
            found = cases.widths(k, mask)
            self.assertEqual(found['chain'], max(cuts))
            self.assertEqual(found['balanced'], max(cuts[1:3]))
            self.assertEqual(found['optimal'], min(found['chain'], found['balanced']))
