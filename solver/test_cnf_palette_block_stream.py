from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_block_stream as audit

indexed = audit.indexed
packed = indexed.frontier.packed
LIMIT = audit.LIMIT


def make_index(n, clauses):
    return indexed.BlockIndex(n, audit.masks(clauses), packed.Meter(limits=LIMIT))


class BlockStreamTests(unittest.TestCase):
    def test_equal_length_prefixes_with_a_common_full_model(self):
        row = audit.distinguishable_histories(4)
        self.assertEqual((row['distinct_profiles'],row['sat_probes'],row['unsat_probes']), (16,32,32))

    def test_composing_neutral_constraints(self):
        singles, doubles, census = audit.edit_catalog()
        self.assertEqual((census['neutral'], census['paired_losses']), (30, {0:405, 1:30}))
        self.assertEqual(set(doubles), {(a,b) for a,b in product(range(3), repeat=2) if a != b})
        for depth in (1, 2, 3):
            n, graph, (a,b) = audit.interacting_family(depth, singles, doubles)
            for first,second in ((a,b), (b,a)):
                index = make_index(n, graph)
                result = index.edit(first, True, 0, index.request_meter(LIMIT))
                self.assertEqual((result['blocks_visited'], result['root_changed']), (1, False))
                verdict,model = index.answer(index.request_meter(LIMIT))
                self.assertEqual(verdict['verdict'], 'sat')
                self.assertTrue(all((model[u],model[v]) != (c,d) for u,c,v,d in graph|{first}))
                result = index.edit(second, True, 1, index.request_meter(LIMIT))
                self.assertEqual((result['blocks_visited'], result['root_changed']), (depth, True))
                self.assertEqual(index.answer(index.request_meter(LIMIT))[0]['verdict'], 'unsat')

    def test_neutral_change_replaces_invalid_saved_witness(self):
        graph = audit.prior.GADGET
        for a,b in audit.prior.endpoint_relation(graph):
            pin = {(0,c,1,d) for c,d in product(range(3), repeat=2) if (a,b) != (c,d)}
            index = make_index(6, graph|pin)
            _,model = index.answer(index.request_meter(LIMIT))
            for u,v in product(range(3),range(3,6)):
                edge = (u,model[u],v,model[v])
                if audit.prior.endpoint_relation(graph|{edge}) != audit.prior.endpoint_relation(graph):
                    continue
                result = index.edit(edge, True, 0, index.request_meter(LIMIT))
                self.assertFalse(result['root_changed'])
                verdict,new_model = index.answer(index.request_meter(LIMIT))
                self.assertEqual((verdict['verdict'], verdict['root_cached']), ('sat', True))
                self.assertNotEqual((new_model[u],new_model[v]), (model[u],model[v]))
                return
        self.fail('expected a neutral edit to invalidate a saved witness')

    def test_rollback_after_staging_and_invalid_revisions(self):
        n = 4
        graph = audit.prior.prior.rectangle_edges(audit.prior.original_edges(n,'clique'))
        for _ in range(2):
            n,graph = audit.prior.expand(n,graph)
        index = make_index(n,graph)
        index.answer(index.request_meter(LIMIT))
        edge = min(graph)
        control = make_index(n,graph)
        meter = control.request_meter(LIMIT)
        control.edit(edge,False,0,meter)
        old_records = [(b.mask,b.record) for b in index.history]
        old_slots = {k:(s.mask,s.counts) for k,s in index.slots.items()}
        for cap in (packed.Limits(work=meter.work-1,storage=LIMIT.storage),
                    packed.Limits(work=LIMIT.work,storage=meter.peak-1)):
            with self.assertRaises(packed.LimitReached):
                index.edit(edge, False, 0, index.request_meter(cap))
            self.assertEqual((index.revision,index.root_model), (0,None))
            self.assertEqual(old_records, [(b.mask,b.record) for b in index.history])
            self.assertEqual(old_slots, {k:(s.mask,s.counts) for k,s in index.slots.items()})
        for bad in ((edge,False,1), (edge,False,False), (edge,True,0), ((0,0,n,0),True,0)):
            with self.assertRaises(ValueError):
                index.edit(*bad,index.request_meter(LIMIT))
        u,c,v,d = edge
        result = index.edit((v,d,u,c), False, 0, index.request_meter(LIMIT))
        self.assertEqual((result['blocks_visited'],index.revision), (2,1))
        self.assertEqual(index.answer(index.request_meter(LIMIT))[0]['verdict'], 'sat')

    def test_two_projected_supports_and_a_direct_support(self):
        double = audit.prior.damage.composed_graph(2,[(0,1),(0,1)],audit.prior.GADGET)
        edge = min(double)
        u,c,v,d = edge
        other = (u,c,v+4,d)
        freed, = audit.prior.endpoint_relation(audit.prior.GADGET-{edge}) - audit.prior.endpoint_relation(audit.prior.GADGET)
        a,b = freed
        pin = {(0,x,1,y) for x,y in product(range(3),repeat=2)}
        index = make_index(10,double|pin)
        self.assertEqual(index.slots[0,1].counts[3*a+b],3)
        for i,key in enumerate((edge,other,(0,a,1,b))):
            patch = index.edit(key,False,i,index.request_meter(LIMIT))
            self.assertEqual(patch['root_changed'],i==2)
            verdict,model = index.answer(index.request_meter(LIMIT))
            self.assertEqual(verdict['verdict'], 'sat' if i==2 else 'unsat')
        self.assertEqual(tuple(model[:2]),freed)

    def test_seeded_stream_with_empty_then_repopulated_scope(self):
        graph = set(audit.prior.GADGET)
        # Pin the endpoints to one pair so changes can yield either verdict.
        graph.update((0,c,1,d) for c,d in product(range(3),repeat=2) if (c,d)!=(0,2))
        index = make_index(6,graph)
        rng = Random(83621)
        cleared = sorted(row for row in graph if (row[0],row[2])==(0,3))
        all_bits = [(u,c,v,d) for u,v in sorted(audit.masks(graph)) for c,d in product(range(3),repeat=2)]
        received = set()
        for rev,key in enumerate(cleared+cleared+rng.choices(all_bits,k=55)):
            add = key not in graph
            index.edit(key, add, rev, index.request_meter(LIMIT))
            graph.symmetric_difference_update({key})
            possible = any(all((assignment[u],assignment[v])!=(c,d) for u,c,v,d in graph)
                           for assignment in product(range(3),repeat=6))
            answer,model = index.answer(index.request_meter(LIMIT))
            received.add(possible)
            self.assertEqual(answer['verdict'], 'sat' if possible else 'unsat')
            if possible:
                self.assertTrue(all((model[u],model[v])!=(c,d) for u,c,v,d in graph))
        self.assertEqual(received, {True,False})

    def test_signed_aliases_and_snapshot(self):
        conflicts = {(0,c,1,d) for c,d in product(range(3),repeat=2)}
        raw,matrix = audit.base.colors.from_conflicts(2,3,sorted(conflicts),827036)
        mutable = [list(row) for row in raw]
        stream = audit.raw_index.RawBlockStream(mutable,packed.Meter(limits=LIMIT))
        mutable.clear()
        source_key = (-matrix[0][1],-matrix[2][4])
        alias = (-matrix[1][1],-matrix[3][4])
        for revision,(add,key,expected) in enumerate((
                (True,alias,'unsat'),(False,source_key[::-1],'unsat'),(False,alias,'sat'),
                (True,alias,'unsat'),(True,alias,'unsat'),(False,alias,'unsat'),(False,alias,'sat'))):
            with self.assertRaises(ValueError):
                stream.edit(key,add,revision+1,stream.index.request_meter(LIMIT))
            with self.assertRaises(ValueError):
                stream.edit((key[0],-key[1]),add,revision,stream.index.request_meter(LIMIT))
            stream.edit(key,add,revision,stream.index.request_meter(LIMIT))
            info,placement = stream.answer(stream.index.request_meter(LIMIT))
            self.assertEqual(info['verdict'],expected)
            self.assertEqual(placement is None,expected=='unsat')
