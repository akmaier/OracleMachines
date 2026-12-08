"""V35: reason-tracking supports for V32's recursion proofs.

V32's restricted supports (cut decisions near a component) fail when unit
propagation from a far decision reaches the component; its sound fallback
(all path decisions) can explode (478,847 lines on one chain). Here every
residual clause carries a REASON: the set of decision literals that explain
the literals removed from it. Propagation unions the reasons of the clause
that became unit (or empty) into the derived literal's reason; removing a
falsified literal adds that literal's reason to the clause's reason. A
component's support is the union of its clauses' reasons; under those
decisions, unit propagation over the source regenerates every removal, so
the component's residual clauses reappear and its lemma is RUP by
construction (still checked). Cut decisions enter as unit clauses whose
reason is the decision itself. Merges, memo and leaves as in V32.
Inputs: V32's 53 chain proofs. Comparator: V32 (restricted / fallback).

Run from the repository root: python3 -m experiments.claude_v35_reason_supports
Written by Opus (Claude Opus 5.5) for todo.md task V35.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import networkx as nx

import experiments.claude_v16_recursive_separators as V16
import experiments.claude_v18_fast_rup as V18
import experiments.claude_v30_union as V30
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal

OUT = Path('experiments/results/claude-v35-reason-supports')
EMPTY = frozenset()


def propagate(cls):
    """cls: list of (clause, reason). Returns (residual list, None) or (None, conflict reason)."""
    val, why = {}, {}
    cur = list(cls)
    while True:
        out, unit = [], None
        for c, r in cur:
            if any(val.get(abs(l)) == (l > 0) for l in c):
                continue
            rest, rr = [], r
            for l in c:
                if abs(l) in val:
                    rr = rr | why[abs(l)]
                else:
                    rest.append(l)
            if not rest:
                return None, rr
            if len(rest) == 1 and unit is None:
                unit = (rest[0], rr)
            out.append((tuple(rest), rr))
        if unit is None:
            return out, None
        l, rr = unit
        val[abs(l)] = l > 0
        why[abs(l)] = rr
        cur = out


class Prover:
    def __init__(self, max_cut=2):
        self.lines, self.memo, self.meter, self.max_cut = [], {}, Counter(), max_cut

    @staticmethod
    def lemma(sup):
        return tuple(sorted((-l for l in sup), key=abs))

    def node(self, cls):
        """cls: list of (clause, reason). Returns the support (frozenset of decisions) or None if SAT."""
        self.meter['calls'] += 1
        rest, conflict = propagate(cls)
        if rest is None:
            key = ('conflict', conflict)
            if key not in self.memo:
                self.lines.append(self.lemma(conflict))
                self.memo[key] = conflict
            return conflict
        if not rest:
            return None
        g = primal([c for c, _ in rest])
        comps = list(nx.connected_components(g))
        if len(comps) > 1:
            for comp in comps:
                s = self.node([(c, r) for c, r in rest if abs(c[0]) in comp])
                if s is not None:
                    return s
            return None
        sup = frozenset().union(*(r for _, r in rest))
        key = (frozenset(frozenset(c) for c, _ in rest), sup)
        if key in self.memo:
            self.meter['memo_hits'] += 1
            return self.memo[key]
        saved = V16.MAX_CUT
        V16.MAX_CUT = self.max_cut
        try:
            cut = V16.balanced_cut(g) if g.number_of_nodes() > V16.SMALL else None
        finally:
            V16.MAX_CUT = saved
        plain = [c for c, _ in rest]
        if cut is None:
            core = V30.dpll_prove(plain)
            if core is None:
                self.memo[key] = None
                return None
            neg = [-l for l in sup]
            self.lines.extend(tuple(sorted(set(c) | set(neg), key=abs)) for c in core)
            self.meter['leaf_lines'] += len(core)
            self.memo[key] = sup
            return sup
        self.meter['splits'] += 1
        child = {}
        for bits in product((False, True), repeat=len(cut)):
            lits = [(v if b else -v) for v, b in zip(cut, bits)]
            s = self.node(list(rest) + [((l,), frozenset([l])) for l in lits])
            if s is None:
                self.memo[key] = None
                return None
            child[bits] = s
        cut_lits = set(cut) | {-v for v in cut}
        U = frozenset(l for s in child.values() for l in s if l not in cut_lits)
        for j in range(len(cut) - 1, -1, -1):
            for bits in product((False, True), repeat=j):
                pre = [(v if b else -v) for v, b in zip(cut[:j], bits)]
                self.lines.append(self.lemma(U | set(pre)))
        self.memo[key] = U
        return U


def prove(src, max_cut=2, small=32):
    p = Prover(max_cut)
    saved = V16.SMALL
    V16.SMALL = small
    try:
        sup = p.node([(tuple(c), EMPTY) for c in src])
    finally:
        V16.SMALL = saved
    if sup is None:
        return None, p.meter
    if sup:
        p.lines.append(p.lemma(sup))
    return p.lines, p.meter


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_v13_tuned_panel as V13
    import experiments.claude_v32_compact_recursion as V32
    v32 = {r['name']: r for r in json.loads((V32.OUT / 'run.json').read_text())['rows']}
    xs = [x for x in V16.inputs() if x['name'] in v32]
    xs += [dict(name=x['name'], family=x['family'], raw=x['raw']) for x in V13.inputs()[0] if x['name'] in v32]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            src = [tuple(c) for c in R.physical_normalize([tuple(c) for c in x['raw']], Counter())]
            t0 = time.process_time()
            lines, meter = prove(src)
            t1 = time.process_time()
            ok = V18.check(src, lines)[0] if lines else None
            t2 = time.process_time()
            ref = v32[x['name']]
            row = dict(name=x['name'], lines=len(lines) if lines else None, build=round(t1 - t0, 2),
                       check=round(t2 - t1, 2), accepted=ok, v32_lines=ref['lines'], v32_mode=ref['mode'],
                       v32_time=ref['build_and_check'], **dict(meter))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = dict(inputs=len(rows), accepted=sum(r['accepted'] is True for r in rows),
             within_8s=sum(r['accepted'] is True and r['build'] + r['check'] <= 8 for r in rows),
             max_time=max(r['build'] + r['check'] for r in rows),
             max_lines=max(r['lines'] or 0 for r in rows),
             v32_fallback_cases=[{k: r[k] for k in ('name', 'lines', 'build', 'check', 'v32_lines', 'v32_time')}
                                 for r in rows if r['v32_mode'] == 'all_decisions'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
