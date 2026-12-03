from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_batch as bench

batch, indexed = bench.batch,bench.indexed


def build(n, graph):
    meter = indexed.Meter(limits=bench.LIMIT)
    index = indexed.BlockIndex(n,bench.source.masks(graph),meter)
    return index


def direct(n, masks):
    return any(all(not mask&(1<<(3*w[x]+w[y])) for (x,y),mask in masks.items())
               for w in product(range(3),repeat=n))


def snapshot(index):
    return (index.revision,index.trial_token,index.root_model,dict(index.source),
            [(s.counts,s.mask) for s in index.slots.values()],
            [(b.mask,b.record) for b in index.history])


class BatchedPaletteTests(unittest.TestCase):
    def test_complete_replacements_and_joins_against_enumeration(self):
        graph = bench.generator.GADGET | {(0,0,1,1)}
        index = build(6,graph)
        scopes = sorted(index.source)
        profile = batch.compile_marked(index,scopes,index.request_meter(bench.LIMIT))
        rng = Random(22231)
        before = snapshot(index)
        for _ in range(60):
            masks = {s:rng.randrange(512) for s in rng.sample(scopes,rng.randrange(len(scopes)+1))}
            target = {**index.source,**masks}
            expected = direct(6,target)
            self.assertEqual(profile.decide([target[s] for s in scopes],indexed.Meter()),expected)
            with index.trial_masks(masks,0,index.request_meter(bench.LIMIT)) as info:
                result,model = index.answer(index.request_meter(bench.LIMIT))
                self.assertEqual(result['verdict']=='sat',expected)
                self.assertLessEqual(info['compiled_blocks'],1)
                if model is not None:
                    self.assertTrue(all(not mask & (1<<(3*model[x]+model[y])) for (x,y),mask in target.items()))
            self.assertEqual(snapshot(index),before)

    def test_parallel_producers_direct_input_and_rollback_at_caps(self):
        graph = bench.generator.damage.composed_graph(2,[(0,1)]*2,bench.generator.GADGET)
        graph.update((0,c,1,d) for c,d in product(range(3),repeat=2) if c!=d)
        index = build(10,graph)
        scopes = [(0,1),(0,3),(0,7),(2,5)]
        profile = batch.compile_marked(index,scopes,index.request_meter(bench.LIMIT))
        before = snapshot(index)
        for values in ([0]*4,[38,1,28,5],[511]*4,[index.source[s] for s in scopes]):
            updates = dict(zip(scopes,values))
            expected = bench.sequential(index,updates,index.request_meter(bench.LIMIT),False)[0]
            m = index.request_meter(bench.LIMIT)
            answer,_,info = bench.simultaneous(index,updates,m,True)
            self.assertEqual(answer,expected)
            self.assertEqual(profile.decide(values,indexed.Meter()),answer=='sat')
            self.assertLessEqual(info['compiled_blocks'],2)
            for work in (max(0,m.work//2),m.work-1):
                limited = index.request_meter(indexed.frontier.packed.Limits(work=work,storage=bench.LIMIT.storage))
                with self.assertRaises(indexed.frontier.packed.LimitReached):
                    bench.simultaneous(index,updates,limited,True)
                self.assertEqual(snapshot(index),before)
        with self.assertRaises(ValueError):
            with index.trial_masks({scopes[0]:0,scopes[1]:512},0,index.request_meter(bench.LIMIT)):
                pass
        self.assertEqual(snapshot(index),before)
        with index.trial_masks({scopes[0]:0},0,index.request_meter(bench.LIMIT)):
            inside = snapshot(index)
            with index.trial_masks({scopes[1]:511},1,index.request_meter(bench.LIMIT)):
                self.assertEqual(index.answer(index.request_meter(bench.LIMIT))[0]['verdict'],'unsat')
            self.assertEqual(snapshot(index),inside)
        self.assertEqual(snapshot(index),before)

    def test_compacted_paths_and_source_free_snapshot(self):
        n = 3
        graph = bench.generator.prior.rectangle_edges(bench.generator.original_edges(n,'clique'))
        for _ in range(3):
            n,graph = bench.generator.expand(n,graph)
        index = build(n,bench.generator.shuffle(n,graph,85078))
        rng = Random(7734)
        one = rng.sample(sorted(index.source),1)
        self.assertLessEqual(len(batch.compile_marked(index,one,index.request_meter(bench.LIMIT)).steps),1)
        scopes = rng.sample(sorted(index.source),17)
        profile = batch.compile_marked(index,scopes,index.request_meter(bench.LIMIT))
        self.assertLessEqual(len(profile.steps),3*len(scopes)-2)
        for _ in range(16):
            masks = [rng.randrange(512) for _ in scopes]
            verdict = bench.sequential(index,dict(zip(scopes,masks)),index.request_meter(bench.LIMIT),False)[0]
            self.assertEqual(profile.decide(masks,indexed.Meter()),verdict=='sat')
        old = [index.source[s] for s in scopes]
        with index.trial_masks({scopes[0]:511},0,index.request_meter(bench.LIMIT)):
            self.assertTrue(profile.decide(old,indexed.Meter()))
        with self.assertRaises(ValueError):
            batch.compile_marked(index,scopes[:1]*2,index.request_meter(bench.LIMIT))
        with self.assertRaises(ValueError):
            profile.decide([False]*17,indexed.Meter())

    def test_raw_multiplicity_cancellation_invalid_suffix_and_stale_query(self):
        g = {(0,c,1,d) for c,d in product(range(3),repeat=2)} | {(1,c,2,c) for c in range(3)}
        raw,mat = bench.source.base.colors.from_conflicts(3,3,sorted(g),9741)
        stream = bench.source.raw_index.RawBlockStream(tuple(map(tuple,raw)),indexed.Meter(limits=bench.LIMIT))
        x = (-mat[0][1],-mat[2][4])
        alias = (-mat[1][1],-mat[2][4])
        y = (-mat[2][4],-mat[4][7])
        def state():
            return (dict(stream.active),dict(stream.support),set(stream.extra),snapshot(stream.index))
        before = state()
        edits = [(alias,True),(x,False),(alias,False),(y,True)]
        with stream.trial_many(edits,0,stream.index.request_meter(bench.LIMIT)):
            answer,model = stream.answer(stream.index.request_meter(bench.LIMIT))
            self.assertEqual(answer['verdict'],'sat')
            self.assertIsNotNone(model)
            with self.assertRaises(ValueError):
                with stream.trial_many([],0,stream.index.request_meter(bench.LIMIT)):
                    pass
        self.assertEqual(state(),before)
        with self.assertRaises(ValueError):
            with stream.trial_many(edits+[(x,False)],0,stream.index.request_meter(bench.LIMIT)):
                pass
        self.assertEqual(state(),before)

    def test_raw_compiler_handles_unlisted_net_noops_and_rejects_stale_trials(self):
        g = {(0,c,1,d) for c,d in product(range(3),repeat=2)} | {(1,c,2,c) for c in range(3)}
        raw,mat = bench.source.base.colors.from_conflicts(3,3,sorted(g),9732)
        stream = bench.source.raw_index.RawBlockStream(tuple(map(tuple,raw)),indexed.Meter(limits=bench.LIMIT))
        x = (-mat[0][1],-mat[2][4])
        alias = (-mat[1][1],-mat[2][4])
        y = (-mat[2][4],-mat[4][7])
        def compile_x():
            return batch.RawMarkedQueries(stream,[x],stream.index.request_meter(bench.LIMIT))
        profile = compile_x()
        ops = [(y,False),(y,True),(alias,True),(x,False),(alias,False)]
        m = profile.request_meter(bench.LIMIT)
        ok,w = profile.answer(iter(ops),m,witness=True)
        self.assertTrue(ok)
        self.assertIsNotNone(w)
        before = (dict(stream.active),dict(stream.support),set(stream.extra),snapshot(stream.index))
        with self.assertRaises(ValueError):
            profile.answer([(y,False)],profile.request_meter(bench.LIMIT))
        cap = indexed.frontier.packed.Limits(work=m.work-1,storage=bench.LIMIT.storage)
        with self.assertRaises(indexed.frontier.packed.LimitReached):
            profile.answer(ops,profile.request_meter(cap),witness=True)
        self.assertEqual((dict(stream.active),dict(stream.support),set(stream.extra),snapshot(stream.index)),before)
        with stream.trial_many([(x,False)],0,stream.index.request_meter(bench.LIMIT)):
            inside = compile_x()
        with stream.trial_many([(alias,True)],0,stream.index.request_meter(bench.LIMIT)):
            with self.assertRaises(ValueError):
                inside.answer([],inside.request_meter(bench.LIMIT))
        stream.edit(alias,True,0,stream.index.request_meter(bench.LIMIT))
        with self.assertRaises(ValueError):
            profile.answer([],profile.request_meter(bench.LIMIT))

    def test_residual_fallback_and_storage_failure_restore_the_base(self):
        graph = {(v,c,v+1,c) for v in range(6) for c in range(3)}
        index = build(7,graph)
        scopes = sorted(index.source)
        profile = batch.compile_marked(index,scopes,index.request_meter(bench.LIMIT))
        self.assertIsNone(profile.core_table)
        self.assertTrue(profile.decide([index.source[s] for s in scopes],indexed.Meter()))
        self.assertFalse(profile.decide([0,2,511,0,0,8],indexed.Meter()))
        meter = index.request_meter(bench.LIMIT)
        before = snapshot(index)
        masks = {s:0 for s in scopes}
        bench.simultaneous(index,masks,meter,True)
        cap = indexed.frontier.packed.Limits(work=bench.LIMIT.work,storage=meter.peak-1)
        with self.assertRaises(indexed.frontier.packed.LimitReached):
            bench.simultaneous(index,masks,index.request_meter(cap),True)
        self.assertEqual(snapshot(index),before)

    def test_matching_membership_recovered_and_conditions_checked(self):
        n,graph,_,a,b,_ = bench.matching_family(3)
        mate = (2,0,1)
        index = build(n,bench.rewire(n,graph,b,mate))
        kernel = batch.compile_matching_queries(index,a,b,index.request_meter(bench.LIMIT))
        self.assertEqual(kernel.mate,mate)
        self.assertFalse(kernel.decide([True,False,False],[False,False,True],indexed.Meter()))
        self.assertTrue(kernel.decide([True,False,False],[True,True,False],indexed.Meter()))
        self.assertIsNone(batch.compile_matching_queries(index,a,a,index.request_meter(bench.LIMIT)))
        # Pin the other side to the value in the common full model: both may coexist.
        compatible = [(scope,1) for scope,_ in b]
        free = batch.compile_matching_queries(index,a,compatible,index.request_meter(bench.LIMIT))
        self.assertEqual(free.mate,(None,)*3)
        self.assertTrue(free.decide([True]*3,[True]*3,indexed.Meter()))
        graph.update((0,c,1,d) for c,d in product(range(3),repeat=2))
        impossible = build(n,graph)
        self.assertIsNone(batch.compile_matching_queries(impossible,a,b,impossible.request_meter(bench.LIMIT)))
