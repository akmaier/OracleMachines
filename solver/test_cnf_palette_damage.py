from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_damage as audit


class PaletteDamageTests(unittest.TestCase):
    def test_partial_and_nonmatching_incidence_prefixes(self):
        # Check every cover assignment after each vertex is inserted, including satisfiable prefixes.
        rng = Random(822403)
        k = 6
        cover = tuple(reversed(range(k)))
        for nonmatching in (False,True):
            constraints = set()
            for v in range(k,k+10):
                for u in range(k):
                    pairs = list(enumerate(rng.sample(range(3),3)))
                    if (u+v)%4 == 0:
                        pairs.pop()
                        if nonmatching:
                            a,b = pairs[0]
                            pairs.append((a,(b+1)%3))
                    constraints.update((u,c,v,d) for c,d in pairs)
                domains,graph,denied = audit.prior.projected(v+1,constraints)
                info = {}
                kept = audit.old.cover.representatives(
                    cover,range(k,v+1),domains,graph,denied,audit.prior.rule.packed.Meter(),
                    info,parity=True,split=True)
                retained = {edge for edge in constraints if edge[2] in kept}
                self.assertEqual(audit.truth(k,v+1,retained),audit.truth(k,v+1,constraints))
                self.assertGreater(info['equation_rank'],0)
                self.assertGreater(info['forbidden_tuples'],0)

    def test_gadget_minimal_for_a_shared_ternary_auxiliary(self):
        gadget = audit.inequality_gadget()
        for omitted in (None,3,4,5):
            relations = {edge for edge in gadget if edge[2] != omitted}
            for a,b in product(range(3),repeat=2):
                counts = 0
                for extra in product(range(3),repeat=4):
                    x = (a,b,*extra)
                    counts += all((x[u],x[v]) != (c,d) for u,c,v,d in relations)
                self.assertEqual(bool(counts), omitted is not None or a!=b)

    def test_same_edge_terminal_has_consistent_witness_across_gadgets(self):
        edges = [(0,1),(1,2),(2,0)]
        gadget = audit.inequality_gadget()
        graph = audit.composed_graph(3,edges,gadget)
        for terminal in product(range(3),repeat=3):
            values = list(terminal)
            for u,v in edges:
                end = (terminal[u],terminal[v])
                extension = next((aux for aux in product(range(3),repeat=4)
                                  if all((end+aux)[i] != c or (end+aux)[j] != d
                                         for i,c,j,d in gadget)),None)
                if extension is None:
                    break
                values.extend(extension)
            if len(values) == 3+4*len(edges):
                self.assertTrue(all((values[u],values[v]) != (c,d) for u,c,v,d in graph))
            self.assertEqual(len(values)==3+4*len(edges), len(set(terminal))==3)
