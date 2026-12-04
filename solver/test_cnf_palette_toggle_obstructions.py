"""Regressions for intrinsic losses, weighted edits, and reflection of full repairs."""
from unittest import TestCase

from experiments import cnf_palette_cyclic_minor as minor
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments import cnf_palette_toggle_obstructions as toggle
from experiments import measure_cnf_palette_toggle_obstructions as audit


class ToggleObstructionTests(TestCase):
    def test_exact_split_ranks_at_small_widths_and_congruence_boundaries(self):
        for s in (*range(4,15),36,37,38):
            for h in range(2,s-1):
                measured = audit.split_rank(s,h)['rank']
                self.assertEqual(toggle.intrinsic_loss(s,h),s*(s-4)-measured,(s,h))

    def test_weighted_antipode_depends_on_subfield_membership(self):
        s = 36
        _,mul = audit.sparse.prior.first_field(s)
        axes = audit.cubic.frobenius_basis(s,mul)
        fixed = 2 ^ audit.sparse.prior.linear(axes[18],2)
        for h,a,loss in ((9,2,18),(12,2,24),(17,2,18),(18,1,206),
                         (18,fixed,206),(18,2,189)):
            support = [(j,1 ^ (a if j == h else 0)) for j in range(2,s-1)]
            maps = audit.sparse.make_maps([support],axes,mul)
            chart = audit.cubic.CubicChart(maps,s,mul)
            self.assertEqual(s*(2*s-7)-len(chart.pivots),loss)
            self.assertEqual(toggle.weighted_intrinsic_loss(s,h,a,mul),loss)

    def test_reflection_preserves_full_joint_rank_in_small_crt_system(self):
        s = 22
        layout = cyclic.OrbitLayout(s)
        controls = set()
        for seed in (47101,47102):
            parts,_ = minor.partition_edits(s,0,seed)
            for h in layout.indices:
                rows = [tuple(set(parts[0])^{h}),*parts[1:]]
                mirrored = [tuple(s-d for d in row) for row in rows]
                direct = cyclic.cyclic_certificate(s,rows,layout=layout)
                other = cyclic.cyclic_certificate(s,mirrored,layout=layout)
                self.assertEqual(direct['full'],other['full'])
                self.assertEqual(direct['missing_lower_bound'],other['missing_lower_bound'])
                controls.add(direct['full'])
        self.assertEqual(controls,{True,False})

    def test_domain_and_next_tight_width(self):
        blocked = {h for h in range(2,784) if toggle.intrinsic_loss(785,h)}
        self.assertEqual(blocked,{262,392,393,523})
        for s,h in ((3,2),(22,1),(82,81)):
            with self.assertRaises(ValueError):
                toggle.intrinsic_loss(s,h)
        for s,h,a in ((22,11,1),(36,18,0)):
            with self.assertRaises(ValueError):
                toggle.weighted_intrinsic_loss(s,h,a,None)

    def test_sparse_edit_reduction_measures_the_remaining_joint_constraints(self):
        for s,edits in ((64,(2,3)),(64,(16,32)),(65,(21,22)),(66,(16,33))):
            reduced = toggle.sparse_edit_loss(s,edits)
            self.assertEqual(reduced['loss'],s*(s-4)-audit.split_rank(s,edits)['rank'])
        for h in range(2,81):
            if h != 41:
                self.assertEqual(toggle.sparse_edit_loss(82,[h])['loss'],toggle.intrinsic_loss(82,h))
        for edits in ((2,783),(2,2),(),(1,2)):
            with self.assertRaises(ValueError):
                toggle.sparse_edit_loss(785,edits)
