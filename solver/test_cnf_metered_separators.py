from dataclasses import replace
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_metered_separators as rule
from experiments import measure_cnf_metered_separators as measure

Meter = rule.packed.Meter


def truth(source):
    names = sorted({abs(v) for c in source for v in c})
    for signs in product((-1,1), repeat=len(names)):
        chosen = {v*s for v,s in zip(names,signs)}
        if all(any(v in chosen for v in c) for c in source):
            return 'sat'
    return 'unsat'


class MeteredSeparatorTests(TestCase):
    def test_boolean_messages_and_cubes_against_all_two_variable_formulas(self):
        clauses = [(s*v,) for v in (1,2) for s in (-1,1)]
        clauses.extend(product((-1,1),(-2,2)))
        for mask in range(1,1<<len(clauses)):
            source = [c for i,c in enumerate(clauses) if mask>>i & 1]
            # Canonicalization removes redundant literals, repetitions and tautologies.
            source.extend([source[0]*2,(29,-29)])
            for reuse in (True,False):
                mode,answer = rule.decide(source,Meter(),reuse=reuse)
                self.assertTrue(mode.startswith('boolean-separator'))
                self.assertEqual(answer.verdict,truth(source))

    def test_choice_domains_and_signed_exclusions_against_all_models(self):
        choices = [[1,-2,3],[-4,5,6]]
        edges = [[-a,-b] for a in choices[0] for b in choices[1]]
        for mask in range(1<<len(edges)):
            source = choices+[c for i,c in enumerate(edges) if mask>>i & 1]
            mode,answer = rule.decide(source,Meter())
            self.assertTrue(mode.startswith('choice-separator'))
            self.assertEqual(answer.verdict,truth(source))

    def test_refutations_bind_source_order_and_the_first_empty_message(self):
        for kind in ('color','implication'):
            short,repair,irrelevant = measure.boundary(kind,10)
            edited = [c for c in short if c!=repair]
            _,proof = rule.propose(short,Meter())
            _,model = rule.propose(edited,Meter())
            with patch.object(rule,'eliminate',side_effect=AssertionError), patch.object(rule,'transition',side_effect=AssertionError):
                self.assertEqual(rule.check(short,proof,Meter()),'unsat')
                self.assertEqual(rule.check(edited,model,Meter()),'sat')
                for stale_source,bad in [(edited,proof),(short,model)]:
                    with self.assertRaises(ValueError):
                        rule.check(stale_source,bad,Meter())
                for bad in [dict(proof,stop=proof['stop']-1),dict(proof,stop=True),
                            dict(proof,order=proof['order'][:-1]),dict(proof,order=[True,*proof['order'][1:]]),
                            dict(proof,kind='foreign')]:
                    with self.assertRaises(ValueError):
                        rule.check(short,bad,Meter())
            self.assertEqual(rule.decide([c for c in short if c!=irrelevant],Meter())[1].verdict,'unsat')

    def test_subset_refutation_and_model_extension_have_different_obligations(self):
        clauses,_ = rule.normalize([[1,2,3],[4,5,6],[-1,-4],[7]],Meter())
        _,model = rule.try_choice_subset(clauses,Meter(),True)
        self.assertIn(7,model['literals'])
        self.assertEqual(rule.check(clauses,model,Meter()),'sat')
        clauses,_ = rule.normalize([*clauses,[-7]],Meter())
        self.assertIsNone(rule.try_choice_subset(clauses,Meter(),True))
        base,repair,_ = measure.boundary('color',7)
        clauses,_ = rule.normalize([*base,[2000]],Meter())
        _,proof = rule.try_choice_subset(clauses,Meter(),True)
        self.assertEqual(proof['kind'],'choice-subset')
        self.assertEqual(rule.check(clauses,proof,Meter()),'unsat')
        with self.assertRaises(ValueError):
            rule.check([c for c in [*base,[2000]] if c!=repair],proof,Meter())

    def test_child_relation_coordinates_and_bits_affect_transitions(self):
        sizes = (2,2,2)
        for coords in [(0,1),(0,2),(2,0),(1,2)]:
            for live in product((0,1),repeat=4):
                terms = (((0,0),(1,1)),)
                witnesses,bits = rule.transition(sizes,terms,[(coords,bytes(live))],Meter())
                for i,(a,b) in enumerate(product(range(2),repeat=2)):
                    def valid(d):
                        assignment = (d,a,b)
                        return not (d==0 and a==1) and live[2*assignment[coords[0]]+assignment[coords[1]]]
                    first = next((d for d in range(2) if valid(d)),rule.DEAD)
                    self.assertEqual((witnesses[i],bool(bits[i])),(first,first!=rule.DEAD))

    def test_excessive_bags_decline_and_resources_precede_table_evaluation(self):
        clique = {i:set(range(9))-{i} for i in range(9)}
        self.assertIsNone(rule.schedule(clique,{i:(0,1) for i in clique},Meter()))
        source,_,_ = measure.boundary('color',10)
        _,proof = rule.propose(source,Meter())
        for limits in (replace(rule.packed.Limits(),storage=650),replace(rule.packed.Limits(),work=50)):
            with self.assertRaises(rule.packed.LimitReached), patch.object(rule,'transition',side_effect=AssertionError):
                rule.propose(source,Meter(limits=limits))
            with self.assertRaises(rule.packed.LimitReached), patch.object(rule.choice,'make_table',side_effect=AssertionError):
                rule.check(source,proof,Meter(limits=limits))

    def test_repeated_signed_bags_save_tables(self):
        source,repair,_ = measure.boundary('color',32)
        source = measure.relabel([c for c in source if c!=repair],914)
        cached,plain = Meter(),Meter()
        self.assertEqual(rule.decide(source,cached),rule.decide(source,plain,reuse=False))
        self.assertGreater(cached.counts['reused_sparse_table'],0)
        self.assertLess(cached.counts['built_sparse_table'],plain.counts['built_sparse_table'])
