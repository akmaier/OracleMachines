from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_blocks as audit


class PaletteBlockTests(unittest.TestCase):
    def test_exact_tables_and_lifts_on_all_single_edits_and_arbitrary_relations(self):
        rng = Random(82143)
        all_pairs = {(u,c,v,d) for u,v in product(range(3),range(3,6))
                     for c,d in product(range(3),repeat=2)}
        graphs = [audit.GADGET]+[audit.GADGET ^ {edge} for edge in sorted(all_pairs)]
        graphs += [{edge for edge in sorted(all_pairs) if rng.random()<0.45} for _ in range(24)]
        cache = {}
        for graph in graphs:
            choices,_,denied = audit.prior.projected(6,graph)
            choices = [tuple(rng.sample(domain,3)) for domain in choices]
            nodes = (*rng.sample((0,1),2),2,*rng.sample((3,4,5),3))
            expected = audit.endpoint_relation(graph)
            for reuse in (False,True):
                meter = audit.prior.rule.packed.Meter()
                roles,domains,key = audit.blocks.local_description(nodes,choices,denied,meter,reuse)
                if not reuse or key not in cache:
                    table = audit.blocks.compile_table(key,meter)
                    if reuse:
                        cache[key] = table
                else:
                    table = cache[key]
                actual = set()
                for (a,b),ext in zip(product(range(3),repeat=2),table):
                    if ext is None:
                        continue
                    assigned = {v:domain[c] for v,domain,c in zip(roles,domains,(a,b,*ext))}
                    digits = [assigned[v]%3 for v in range(6)]
                    self.assertTrue(all((digits[u],digits[v])!=(c,d) for u,c,v,d in graph))
                    actual.add(tuple(digits[:2]))
                self.assertEqual(expected,actual)

    def test_parallel_blocks_and_original_terminal_edge_conjoin(self):
        # The two blocks forbid differences 0 and 1; the direct edge forbids difference 2.
        double = audit.damage.composed_graph(2,[(0,1),(0,1)],audit.GADGET)
        shifted = {(u,(c+1)%3 if u==1 and v>=6 else c,v,d) for u,c,v,d in double}
        direct = {(0,c,1,(c+2)%3) for c in range(3)}
        for scope,verdict in [(direct,'unsat'),(direct-{(0,0,1,2)},'sat')]:
            for scheme in audit.blocks.SCHEMES:
                row = audit.prior.run_projection(10,shifted|scope,audit.base.SCALING,scheme)
                self.assertEqual(row['verdict'],verdict)
                self.assertEqual(row['block_layers'][0]['blocks'],2)
                self.assertEqual(row['block_layers'][0]['residual_edges'],1)

    def test_ambiguous_isolated_block_and_broken_boundaries(self):
        rows = audit.compare(6,audit.GADGET,'sat')['runs']
        layer = rows['block-reuse']['block_layers'][0]
        self.assertEqual((layer['blocks'],layer['ambiguous_centers'],layer['overlapping_candidates']),
                         (1,2,1))
        choices,graph,_ = audit.prior.projected(6,audit.GADGET)
        # One extra neighbor on each side destroys both private twin triples.
        graph.extend(({0},{3}))
        graph[0].add(len(choices))
        graph[3].add(len(choices)+1)
        self.assertEqual(audit.blocks.discover(graph,audit.prior.rule.packed.Meter(),{}),[])

    def test_nested_blocks_and_resource_stop(self):
        n = 4
        edges = audit.prior.rectangle_edges(audit.original_edges(n,'clique'))
        for _ in range(2):
            n,edges = audit.expand(n,edges)
        shuffled = audit.shuffle(n,edges,9164)
        row = audit.prior.run_projection(n,shuffled,audit.base.SCALING,'block-reuse')
        layers = row['block_layers']
        self.assertEqual(row['verdict'],'unsat')
        self.assertEqual([layer['blocks'] for layer in layers],[54,6])
        self.assertLessEqual(sum(layer['tables_built'] for layer in layers),6)
        stopped = audit.prior.run_projection(n,shuffled,audit.prior.rule.packed.Limits(work=120),
                                             'block-reuse')
        self.assertEqual((stopped['verdict'],stopped['stopped_in']),('open','block_discovery'))
