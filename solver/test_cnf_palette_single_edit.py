from itertools import permutations, product
from random import Random
import unittest

from experiments import cnf_palette_single_edit as single
from experiments import measure_cnf_palette_block_stream as previous

indexed = single.indexed
LIMIT = previous.LIMIT
packed = indexed.frontier.packed


def compile_profiles(n, masks):
    meter = indexed.Meter(limits=LIMIT)
    index = indexed.BlockIndex(n, masks, meter)
    effects = single.RootEffects(index, meter)
    profiles = single.DecisionProfiles(effects, meter)
    return index, effects, profiles


class SingleEditTests(unittest.TestCase):
    def test_all_512_distinct_response_functions(self):
        equality = single.FULL ^ indexed.blocks.IDENTITY_MASK
        for support in range(512):
            _, _, profiles = compile_profiles(3, {(0,1):511, (0,2):511^support, (1,2):equality})
            meter = profiles.request_meter(LIMIT)
            self.assertFalse(profiles.baseline)
            self.assertEqual(profiles.scopes[0,1][1], support)
            for i in range(9):
                self.assertEqual(profiles.flip((0,i//3,1,i%3),meter), bool(support & (1<<i)))
            for mask in range(512):
                self.assertEqual(profiles.replace(0,1,mask,meter), bool(support & ~mask))

    def test_nine_by_nine_relation_through_overlapping_producers(self):
        gadget = previous.prior.GADGET
        graph = previous.prior.damage.composed_graph(2,[(0,1)]*2,gadget)
        # Shift the second block's terminal names to make its support different.
        graph = {(x,(a+1)%3 if x==1 and y>=6 else a,y,b) for x,a,y,b in graph}
        graph.add((0,0,1,2))
        masks = previous.masks(graph)
        _, effects, profiles = compile_profiles(10,masks)
        meter = effects.request_meter(LIMIT)
        rng = Random(54194)
        for u,v in sorted(masks):
            for mask in (0, 511, masks[u,v], rng.randrange(512)):
                edited = {row for row in graph if (row[0],row[2])!=(u,v)}
                edited.update((u,c,v,d) for c,d in product(range(3),repeat=2) if mask & (1<<(3*c+d)))
                allowed = {(c,d) for c,d in product(range(3),repeat=2) if (0,c,1,d) not in edited}
                for offset in (0,4):
                    local = {(x if x<2 else x-offset,a,y-offset,b) for x,a,y,b in edited
                             if 3+offset<=y<=5+offset}
                    allowed &= previous.prior.endpoint_relation(local)
                expected = 511 ^ sum(1<<(3*c+d) for c,d in allowed)
                self.assertEqual(effects.replace(v,u,indexed.transpose(mask),meter), ((0,1),expected))
                self.assertEqual(profiles.replace(u,v,mask,meter), bool(allowed))

    def test_snapshot_and_trial_rollback_on_work_stop(self):
        n = 4
        graph = previous.prior.prior.rectangle_edges(previous.prior.original_edges(n,'clique'))
        for _ in range(2):
            n,graph = previous.prior.expand(n,graph)
        index, effects, profiles = compile_profiles(n,previous.masks(graph))
        edge = min(graph)
        meter = index.request_meter(LIMIT)
        with index.trial(edge,False,0,meter):
            result,_ = index.answer(meter)
            self.assertEqual(result['verdict'],'sat')
        self.assertIs(index.root_model,indexed.UNKNOWN)
        with self.assertRaises(packed.LimitReached):
            meter = index.request_meter(packed.Limits(work=meter.work-1,storage=LIMIT.storage))
            with index.trial(edge,False,0,meter):
                index.answer(meter)
        self.assertIs(index.root_model,indexed.UNKNOWN)
        self.assertEqual(index.revision,0)
        index.edit(edge,False,0,index.request_meter(LIMIT))
        self.assertFalse(profiles.baseline)
        self.assertTrue(profiles.flip(edge,profiles.request_meter(LIMIT)))
        self.assertEqual(index.answer(index.request_meter(LIMIT))[0]['verdict'],'sat')

    def test_raw_aliases_and_read_only_queries(self):
        graph = {(0,c,1,d) for c,d in product(range(3),repeat=2)}
        raw, matrix = previous.base.colors.from_conflicts(2,3,sorted(graph),825123)
        initial = (-matrix[0][1],-matrix[2][4])
        alias = (-matrix[1][1],-matrix[3][4])
        raw = tuple(map(tuple,raw)) + (alias,)
        meter = indexed.Meter(limits=LIMIT)
        stream = previous.raw_index.RawBlockStream(raw,meter)
        query = single.RawDecisionQueries(stream,meter)
        for key in (initial,alias):
            self.assertFalse(query.query(key,False,query.request_meter(LIMIT)))
            result,_ = stream.trial_answer(key[::-1],False,0,stream.index.request_meter(LIMIT))
            self.assertEqual(result['verdict'],'unsat')
        stream.edit(alias,False,0,stream.index.request_meter(LIMIT))
        with self.assertRaises(ValueError):
            query.query(initial,False,query.request_meter(LIMIT))
        query = single.RawDecisionQueries(stream,stream.index.request_meter(LIMIT))
        self.assertTrue(query.query(initial,False,query.request_meter(LIMIT)))
        meter = stream.index.request_meter(LIMIT)
        result,_ = stream.trial_answer(initial,False,1,meter)
        with self.assertRaises(packed.LimitReached):
            small = packed.Limits(work=meter.work-1,storage=LIMIT.storage)
            stream.trial_answer(initial,False,1,stream.index.request_meter(small))
        self.assertEqual((result['verdict'],stream.index.revision),('sat',1))
        self.assertEqual(stream.answer(stream.index.request_meter(LIMIT))[0]['verdict'],'unsat')
        with self.assertRaises(ValueError):
            query.query(alias,False,query.request_meter(LIMIT))

    def test_three_clean_states_at_increasing_depth(self):
        prior = previous.prior
        families = [(3,prior.original_edges(3,'cycle'),{9}),
                    (4,prior.original_edges(4,'clique'),{3}),
                    (5,prior.original_edges(5,'clique'),{0}),
                    (6,prior.original_edges(4,'clique')+[(0,4),(0,5),(4,5)],{0,3})]
        for n,edges,counts in families:
            graph = prior.prior.rectangle_edges(edges)
            for depth in (1,2):
                n,graph = prior.expand(n,graph)
                masks = previous.masks(prior.shuffle(n,graph,833000+depth))
                index,_,general = compile_profiles(n,masks)
                clean = single.CleanDecisionProfiles(index,index.request_meter(LIMIT))
                self.assertEqual(clean.scopes,general.scopes)
                self.assertEqual({row.bit_count() for _,row in clean.scopes.values()},counts)

    def test_specialization_declines_mixed_and_partially_pinned_contexts(self):
        graph = previous.prior.GADGET | {(0,1,1,0)}
        index,_,_ = compile_profiles(6,previous.masks(graph))
        with self.assertRaisesRegex(ValueError,'multiple producers'):
            single.CleanDecisionProfiles(index,index.request_meter(LIMIT))
        # Two separate external edges enforce a single named root tuple.
        graph = set(previous.prior.GADGET)
        graph.update((0,c,6,d) for c,d in product(range(3),repeat=2) if c!=0)
        graph.update((1,c,6,d) for c,d in product(range(3),repeat=2) if c!=2)
        index,_,general = compile_profiles(7,previous.masks(graph))
        self.assertTrue(general.baseline)
        with self.assertRaisesRegex(ValueError,'root context'):
            single.CleanDecisionProfiles(index,index.request_meter(LIMIT))

    def test_flat_odd_cycles_and_inconsistent_root_pairings(self):
        for rotated in (False,True):
            identity = indexed.blocks.IDENTITY_MASK
            twist = sum(1<<(3*i+(i+1)%3) for i in range(3)) if rotated else identity
            index,_,general = compile_profiles(3,{(0,1):identity,(1,2):identity,(0,2):twist})
            clean = single.CleanDecisionProfiles(index,index.request_meter(LIMIT))
            self.assertEqual(clean.scopes,general.scopes)
            self.assertEqual(clean.root_method,'enumeration' if rotated else 'color-symmetry')
            self.assertEqual(clean.root_calls,0 if rotated else 4)

    def test_arbitrary_boundaries_after_two_layers(self):
        from experiments import measure_cnf_palette_single_edit as audit
        layers = audit.transported_shape_layers()['layers']
        self.assertEqual([(r['labeled'],r['classes']) for r in layers],
                         [(512,74),(330,46),(272,36),(248,34)])
        graph = {(0,c,1,c) for c in range(3)}
        n = 2
        for _ in range(2):
            n,graph = previous.prior.expand(n,graph)
        masks = previous.masks(graph)
        frames = [tuple(3*p[b]+p[a] if swap else 3*p[a]+p[b] for a,b in product(range(3),repeat=2))
                  for p in permutations(range(3)) for swap in (False,True)]
        for outside in (1,9,83,197,269,439):
            source = dict(masks)
            source[0,n] = 511^outside
            source[1,n] = 511^indexed.blocks.IDENTITY_MASK
            index,effects,profiles = compile_profiles(n+1,source)
            self.assertEqual(len(index.history),10)
            for scope,mask in masks.items():
                root,_ = effects.replace(*scope,mask,effects.request_meter(LIMIT))
                self.assertEqual(root,(0,1))
                support = profiles.scopes[scope][1]
                perm = indexed.blocks.MATCHINGS[mask]
                aligned = sum(1<<(3*a+perm.index(b)) for a,b in product(range(3),repeat=2)
                              if support & (1<<(3*a+b)))
                representative = min(sum(1<<j for i,j in enumerate(f) if aligned & (1<<i)) for f in frames)
                self.assertIn(representative,layers[2]['representatives'])

    def test_neutral_single_answers_do_not_compose(self):
        singles,doubles,_ = previous.edit_catalog()
        n,graph,(a,b) = previous.interacting_family(2,singles,doubles)
        index,_,profiles = compile_profiles(n,previous.masks(graph))
        self.assertTrue(all(profiles.flip(edge,profiles.request_meter(LIMIT)) for edge in (a,b)))
        index.edit(a,True,0,index.request_meter(LIMIT))
        index.edit(b,True,1,index.request_meter(LIMIT))
        self.assertEqual(index.answer(index.request_meter(LIMIT))[0]['verdict'],'unsat')
