from itertools import combinations, product
from random import Random
import unittest

from experiments import cnf_palette_joint_edit as joint
from experiments import measure_cnf_palette_block_stream as prior

indexed = joint.indexed
LIMIT = prior.LIMIT


def build(n, graph):
    meter = indexed.Meter(limits=LIMIT)
    base = indexed.BlockIndex(n,prior.masks(graph),meter)
    return base,joint.PairIndex(base,meter)


def brute(n, graph, a, b):
    rows = [0]*9
    rest = [e for e in graph if (e[0],e[2]) not in (a,b)]
    for w in product(range(3),repeat=n):
        if all((w[x],w[y])!=(c,d) for x,c,y,d in rest):
            rows[3*w[a[0]]+w[a[1]]] |= 1 << (3*w[b[0]]+w[b[1]])
    return tuple(rows)


class JointEditTests(unittest.TestCase):
    def test_exact_profiles_for_every_pinned_pair_in_both_orders(self):
        graph = prior.prior.GADGET | {(0,c,1,d) for c,d in product(range(3),repeat=2) if (c,d)!=(0,2)}
        base,pairs = build(6,graph)
        kinds = set()
        for a,b in combinations(sorted(base.source),2):
            for x,y in ((a,b),(b,a)):
                profile = pairs.compile_pair(x,y,pairs.request_meter(LIMIT))
                self.assertEqual(profile.rows,brute(6,graph,x,y))
                kinds.add(profile.join)
                for f,g in [(0,0),(511,0),(0b111000111,0b000111000)]:
                    result = pairs.decide(x,y,f,g,pairs.request_meter(LIMIT))
                    self.assertEqual(result,profile.allows(f,g,indexed.Meter(limits=LIMIT)))
        self.assertEqual(kinds,{'shared-scope','block'})

    def test_two_producers_at_a_scope_with_a_third_direct_support(self):
        graph = prior.prior.damage.composed_graph(2,[(0,1)]*2,prior.prior.GADGET)
        graph.update((0,c,1,d) for c,d in product(range(3),repeat=2) if c!=d)
        base,pairs=build(10,graph)
        a,b=(0,3),(0,7)
        profile = pairs.compile_pair(a,b,pairs.request_meter(LIMIT))
        self.assertEqual(profile.join,'shared-scope')
        self.assertEqual(profile.rows,brute(10,graph,a,b))
        with base.trial_mask(a,0,0,base.request_meter(LIMIT)):
            with self.assertRaises(ValueError):
                pairs.compile_pair(a,b,pairs.request_meter(LIMIT))
        self.assertEqual(base.revision,0)
        self.assertEqual(profile.rows,pairs.compile_pair(a,b,pairs.request_meter(LIMIT)).rows)

    def test_independent_roots_and_joint_truth_surviving_two_individual_misses(self):
        graph = {(0,c,1,c) for c in range(3)} | {(1,c,2,c) for c in range(3)}
        graph |= {(0,c,2,d) for c,d in product(range(3),repeat=2) if c!=d}
        base,pairs=build(3,graph)
        a,b=(0,1),(1,2)
        profile=pairs.compile_pair(a,b,pairs.request_meter(LIMIT))
        self.assertEqual((profile.join,profile.rows),('residual',brute(3,graph,a,b)))
        n,graph,(e,f)=prior.interacting_family(3,*prior.edit_catalog()[:2])
        base,pairs=build(n,graph)
        a,x=joint.single.named_bit(e)
        b,y=joint.single.named_bit(f)
        profile=pairs.compile_pair(a,b,pairs.request_meter(LIMIT))
        left,right=base.source[a],base.source[b]
        for lm,rm,expected in [(left|x,right,True),(left,right|y,True),(left|x,right|y,False)]:
            self.assertEqual(profile.allows(lm,rm,indexed.Meter(limits=LIMIT)),expected)
            self.assertEqual(pairs.decide(a,b,lm,rm,pairs.request_meter(LIMIT)),expected)

    def test_pinned_residual_solver_respects_shared_values_and_infeasible_points(self):
        graph = {(i,c,i+1,c) for i in range(4) for c in range(3)}
        graph.update((0,c,4,d) for c,d in product(range(3),repeat=2) if c!=d)
        base,pairs = build(5,graph)
        for a,b in [((0,1),(0,4)),((0,1),(3,4))]:
            exact = brute(5,graph,a,b)
            profile = pairs.compile_pair(a,b,pairs.request_meter(LIMIT))
            self.assertEqual(profile.rows,exact)
            self.assertEqual(profile.rows,joint.joint_residual(base.roots,base.slots[a],base.slots[b],
                                                               pairs.request_meter(LIMIT),force_enumeration=True))

    def test_arm_products_on_concrete_three_layer_grafts(self):
        gadget = prior.prior.GADGET
        n = 2
        top = (0,1)
        graph = {(0,c,1,c) for c in range(3)}
        scope = top
        table = joint.IDENTITY
        for role in [(1,5),(2,3),(0,4)]:
            scopes = sorted({(x,y) for x,_,y,_ in graph})
            first = n+4*scopes.index(scope)
            nodes = [*scope,*range(first,first+4)]
            perm = {c:d for x,c,y,d in graph if (x,y)==scope}
            local = [0]*9
            fixed = [row for row in gadget if (row[0],row[2])!=role]
            for w in product(range(3),repeat=6):
                if all((w[x],w[y])!=(c,d) for x,c,y,d in fixed):
                    left = perm[w[1]] if role[0]==1 else w[role[0]]
                    local[3*w[0]+perm[w[1]]] |= 1<<(3*left+w[role[1]])
            table = tuple(joint.single.union_rows(row,local) for row in table)
            scope = nodes[role[0]],nodes[role[1]]
            n,graph = prior.prior.expand(n,graph)
            # Omit an explicit direct top constraint and the chosen bottom one.
            _,pairs = build(n,graph | {(0,0,1,1)})
            actual = pairs.compile_pair(top,scope,pairs.request_meter(LIMIT))
            self.assertEqual(actual.rows,table)

    def test_trial_revisions_do_not_alias_other_hypothetical_sources(self):
        graph = {(0,c,1,c) for c in range(3)} | {(1,c,2,c) for c in range(3)}
        base,pairs = build(3,graph)
        a,b = (0,1),(1,2)
        with base.trial_mask(a,511,0,base.request_meter(LIMIT)):
            previous = joint.PairIndex(base,base.request_meter(LIMIT))
        with base.trial_mask(b,0,0,base.request_meter(LIMIT)):
            with self.assertRaises(ValueError):
                previous.compile_pair(a,b,previous.request_meter(LIMIT))
        self.assertEqual(pairs.compile_pair(a,b,pairs.request_meter(LIMIT)).rows,brute(3,graph,a,b))

    def test_checked_rotations_decline_four_killing_exclusions(self):
        p=prior.prior
        n,graph=p.expand(3,p.prior.rectangle_edges(p.original_edges(3,'cycle')))
        # First inserted block uses vertices 0,1,3,4,5,6.
        base,_=build(n,graph)
        guard=joint.RotationGuard(base,base.request_meter(LIMIT))
        four=[(0,0,4,1),(0,2,6,1),(1,0,6,0),(1,2,4,2)]
        for size in (1,2,3,4):
            for subset in combinations(four,size):
                edits={}
                for row in subset:
                    scope,bit=joint.single.named_bit(row)
                    edits[scope]=edits.get(scope,base.source[scope])|bit
                self.assertIs(guard.decide(edits,guard.request_meter(LIMIT)),True if size<4 else None)
        rng=Random(34412)
        for _ in range(100):
            a,b=rng.sample(list(base.source),2)
            fresh=[(s,i) for s in (a,b) for i in range(9) if not base.source[s]&(1<<i)]
            edits={s:base.source[s] for s in (a,b)}
            for s,i in rng.sample(fresh,5):
                edits[s] |= 1<<i
            self.assertTrue(guard.decide(edits,guard.request_meter(LIMIT)))

    def test_raw_aliases_checked_witness_and_nested_rollback(self):
        n=3
        graph={(0,c,1,d) for c,d in product(range(3),repeat=2)} | {(1,c,2,c) for c in range(3)}
        raw,mat=prior.base.colors.from_conflicts(n,3,sorted(graph),845043)
        first=(-mat[0][1],-mat[2][4])
        alias=(-mat[1][1],-mat[2][4])
        second=(-mat[2][4],-mat[4][7])
        meter=indexed.Meter(limits=LIMIT)
        stream=prior.raw_index.RawBlockStream(tuple(map(tuple,raw)),meter)
        query=joint.RawPairQueries(stream,first,second,meter)
        edits=((first,False),(second,True))
        trial=query.request_meter(LIMIT)
        ok,model=query.checked_answer(*edits,trial)
        self.assertTrue(ok)
        self.assertIsNotNone(model)
        cap=indexed.frontier.packed.Limits(work=trial.work-1,storage=LIMIT.storage)
        with self.assertRaises(indexed.frontier.packed.LimitReached):
            query.checked_answer(*edits,query.request_meter(cap))
        self.assertEqual(stream.index.revision,0)
        self.assertFalse(query.decide((alias,True),(second,False),query.request_meter(LIMIT)))
        stream.edit(alias,True,0,stream.index.request_meter(LIMIT))
        with self.assertRaises(ValueError):
            query.decide(*edits,query.request_meter(LIMIT))
        with stream.trial(alias,False,1,stream.index.request_meter(LIMIT)):
            self.assertEqual(stream.index.revision,2)
            with stream.trial(first,False,2,stream.index.request_meter(LIMIT)):
                self.assertEqual(stream.answer(stream.index.request_meter(LIMIT))[0]['verdict'],'sat')
        self.assertEqual(stream.index.revision,1)
        self.assertEqual(stream.answer(stream.index.request_meter(LIMIT))[0]['verdict'],'unsat')
