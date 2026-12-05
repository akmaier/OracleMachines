"""Inclusion-minimal sets of unresolved leaves whose refutation settles each UNSAT source.

For each of the 14 unresolved UNSAT `polarity` sources, the archived selected
plan is replayed with the saved options (root hash checked). Treat "leaf l is
refuted" as a Boolean variable. With three-valued evaluation (family leaves at
their value, unrefuted unresolved leaves UNKNOWN, `and` = UNSAT if any child is,
`or` = UNSAT iff both selected edges are, unary rewrites pass the value), root
UNSAT is a monotone function of the refuted set. Its inclusion-minimal true
sets are computed bottom-up:
  family UNSAT -> {{}};  family SAT -> {} (never UNSAT);  unresolved l -> {{l}};
  and -> minimal elements of the union of the children's families;
  or  -> minimal elements of {A u B : A in left, B in right};
  unary -> the child's family.
Each reported set is then checked directly: refuting it makes the root UNSAT,
and dropping any one member leaves the root not UNSAT.

Archived truth values are used only diagnostically: each unresolved leaf is
labelled SAT/UNSAT by an independent DPLL, so sets containing a SAT leaf
(irrefutable) can be separated from sets whose members are all genuinely UNSAT.

Run from the repository root: python3 -m experiments.claude_refutation_frontier
Written by the Claude assistant; the archive is not modified.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import time

from experiments.claude_overlap_frontier import dpll
from experiments.cnf_polarity_horn import PolarityHornInventory
from experiments.compare_cnf_polarity_horn import OPTIONS, UNARY

REPORT = Path('experiments/results/cnf-polarity-horn/report.json')
SET_CAP = 100000


def sha(key):
    return hashlib.sha256(key.encode()).hexdigest()


def minimize(family):
    out = []
    for s in sorted(set(family), key=len):
        if not any(t <= s for t in out):
            out.append(s)
    return out


class Planner:
    def __init__(self, inventory):
        self.inv = inventory
        self.family_value = {}
        self.leaf_cnf = {}
        self.counts = Counter()

    def family(self, key, memo):
        if key in memo:
            return memo[key]
        node = self.inv._load(key)
        kind = node['kind']
        self.counts['node_visits'] += 1
        if kind == 'family':
            if key not in self.family_value:
                self.family_value[key] = dpll([tuple(c) for c in node['cnf']])
            result = [] if self.family_value[key] else [frozenset()]
        elif kind == 'unresolved':
            self.leaf_cnf[sha(key)] = node['cnf']
            result = [frozenset([sha(key)])]
        elif kind == 'and':
            result = minimize([s for e in node['edges'] for s in self.family(e['key'], memo)])
        elif kind == 'or':
            left, right = (self.family(e['key'], memo)
                           for e in node['alternatives'][node['selected']]['edges'])
            self.counts['or_products'] += len(left) * len(right)
            assert len(left) * len(right) <= SET_CAP, 'set explosion'
            result = minimize([a | b for a in left for b in right])
        elif kind in UNARY:
            result = self.family(node['edge']['key'], memo)
        else:
            raise ValueError(kind)
        memo[key] = result
        return result

    def unsat(self, key, refuted, memo):
        """Direct three-valued check: is the root UNSAT when exactly `refuted` leaves are?"""
        if key in memo:
            return memo[key]
        node = self.inv._load(key)
        kind = node['kind']
        if kind == 'family':
            value = not self.family_value[key]
        elif kind == 'unresolved':
            value = sha(key) in refuted
        elif kind == 'and':
            value = any(self.unsat(e['key'], refuted, memo) for e in node['edges'])
        elif kind == 'or':
            value = all(self.unsat(e['key'], refuted, memo)
                        for e in node['alternatives'][node['selected']]['edges'])
        else:
            value = self.unsat(node['edge']['key'], refuted, memo)
        memo[key] = value
        return value


def main():
    raw = REPORT.read_bytes()
    report = json.loads(raw)
    sources = [rec for rec in report['records']
               if rec['mode'] == 'polarity' and not rec['discovery']['summary']['closed']
               and rec['answer'] is False]
    assert len(sources) == 14
    t0 = time.perf_counter()
    inventory = PolarityHornInventory(':memory:', **OPTIONS)
    rows, leaf_truth = [], {}
    singleton_sources = defaultdict(list)
    member_sources = defaultdict(set)
    try:
        planner = Planner(inventory)
        for rec in sources:
            root = inventory.inspect(report['cases'][rec['case']]['source'])['root']['key']
            assert sha(root) == rec['discovery']['root_hash']
            sets = planner.family(root, {})
            plan_leaves = set()
            for s in sets:
                plan_leaves |= s
            # Verification: sufficiency and minimality, by direct evaluation.
            for s in sets:
                assert planner.unsat(root, s, {}), 'set does not settle root'
                for leaf in s:
                    assert not planner.unsat(root, s - {leaf}, {}), 'set not minimal'
            assert not planner.unsat(root, frozenset(), {})  # root is genuinely open
            for leaf in plan_leaves:
                if leaf not in leaf_truth:
                    leaf_truth[leaf] = dpll([tuple(c) for c in planner.leaf_cnf[leaf]])
            feasible = [s for s in sets if not any(leaf_truth[l] for l in s)]
            assert feasible, 'archived UNSAT root must have an all-UNSAT refutation set'
            for s in sets:
                if len(s) == 1:
                    singleton_sources[next(iter(s))].append(rec['case'])
                for leaf in s:
                    member_sources[leaf].add(rec['case'])
            sizes = Counter(len(s) for s in sets)
            fsizes = Counter(len(s) for s in feasible)
            rows.append(dict(
                case=rec['case'], group=report['cases'][rec['case']]['group'],
                unresolved_leaves_in_plan=rec['discovery']['dag']['unresolved_distinct_leaves'],
                minimal_sets=len(sets), set_sizes=dict(sorted(sizes.items())),
                feasible_sets=len(feasible), feasible_set_sizes=dict(sorted(fsizes.items())),
                smallest_feasible=sorted(sorted(l[:12] for l in s) for s in feasible
                                         if len(s) == min(fsizes))[:5],
                leaf_shapes={l[:12]: dict(variables=len({abs(x) for c in planner.leaf_cnf[l] for x in c}),
                                          clauses=len(planner.leaf_cnf[l]),
                                          max_width=max(map(len, planner.leaf_cnf[l])))
                             for l in sorted(plan_leaves)},
                leaves_in_some_set=len(plan_leaves),
                sat_leaves_in_some_set=sum(leaf_truth[l] for l in plan_leaves)))
        counts = planner.counts
    finally:
        inventory.close()

    shared = {l[:12]: sorted(c) for l, c in member_sources.items() if len(c) > 1}
    multi_singletons = {l[:12]: sorted(c) for l, c in singleton_sources.items() if len(c) > 1}
    result = dict(
        report_sha256=hashlib.sha256(raw).hexdigest(),
        unsat_sources=len(rows),
        sources=rows,
        single_leaf_settling_multiple_sources=multi_singletons,
        single_leaf_settling_one_source={l[:12]: c for l, c in singleton_sources.items()},
        leaves_shared_by_minimal_sets_of_several_sources=shared,
        distinct_leaves_in_some_set=len(member_sources),
        of_which_sat=sum(leaf_truth[l] for l in member_sources),
        work=dict(counts, seconds=round(time.perf_counter() - t0, 2)),
    )
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
