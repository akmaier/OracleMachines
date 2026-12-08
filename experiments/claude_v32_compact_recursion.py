"""V32: compact RUP proofs for V16's recursion -- one lemma per refuted component.

V30's rprove widened every memoized sub-proof under every boundary value it
was reused under (16 blocks: 533 lines; 64: 38,455 lines, 13 s check; 256:
no finish). Here a refuted component C emits ONE lemma: the negation of its
support -- the assigned literals (decisions and UP-derived) whose variables
occur in source clauses touching C's variables. Under the support, the
source clauses touching C reduce exactly to C's clauses, so:
  * a small component's DPLL lines (V30.dpll_prove, relative to C) widened by
    the negated support are RUP over the source; the last is the lemma;
  * a UP conflict gives the lemma directly;
  * supports contain CUT DECISIONS only (UP consequences are re-derived by
    the checker's propagation), restricted to decisions on variables of source
    clauses touching the component; at a cut S the node's lemma is not(U),
    U = union of the children's supports minus S's literals, via binary
    merges over S. Whether the restricted supports suffice (propagation from
    far decisions not reaching the component) is decided by the checker;
  * components: a refuted component's lemma is the node's lemma.
Lemmas are memoized by (component clauses, support): a repeated sub-problem
emits nothing. Proof mode recurses down to components of <= 32 variables
(swept 16 / 32 / 64 on 16-, 64- and 256-block chains: 32 and 16 give the
same proofs, 64 gives 6x more lines at 64 blocks). At the root the support is empty and the lemma is ().
Checked by V18's checker. If the restricted-support proof is rejected, it is
rebuilt with every path decision in each support (always sound: UP from all
decisions regenerates the search's assignment) and checked again.
Inputs: V16's 36 chains, V13's sepchain_k16 / k32 (unperturbed UNSAT).
Comparator: V30.rprove (lines, CPU) where it finishes.

Run from the repository root: python3 -m experiments.claude_v32_compact_recursion
Written by Opus (Claude Opus 5.5) for todo.md task V32.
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

OUT = Path('experiments/results/claude-v32-compact-recursion')


class Prover:
    def __init__(self, src, max_cut=2, restrict=True):
        self.restrict = restrict
        self.src = [tuple(c) for c in src]
        self.by_var = {}
        for i, c in enumerate(self.src):
            for l in c:
                self.by_var.setdefault(abs(l), []).append(i)
        self.lines, self.memo, self.meter, self.max_cut = [], {}, Counter(), max_cut

    def support(self, vars_c, assign):
        if not self.restrict:                       # every decision on the path: always sound
            return frozenset((v if b else -v) for v, b in assign.items())
        touched = {abs(l) for v in vars_c for i in self.by_var.get(v, ()) for l in self.src[i]}
        return frozenset((v if assign[v] else -v) for v in touched if v in assign)

    def lemma(self, sup):
        return tuple(sorted((-l for l in sup), key=abs))

    def node(self, cls, assign, dec=None):
        dec = dec or {}
        """Refute cls (= source restricted by assign, one or more components); return the support or None if SAT."""
        self.meter['calls'] += 1
        r = V16.propagate(cls, assign)
        if r is None:
            sup = self.support({abs(l) for c in cls for l in c}, dec)
            key = ('conflict', frozenset(frozenset(c) for c in cls), sup)
            if key not in self.memo:
                self.lines.append(self.lemma(sup))
                self.memo[key] = sup
            return sup
        rest, new = r
        if not rest:
            return None
        g = primal(rest)
        comps = list(nx.connected_components(g))
        if len(comps) > 1:
            for comp in comps:
                sub = [c for c in rest if abs(c[0]) in comp]
                s = self.node(sub, new, dec)
                if s is not None:
                    return s
            return None
        vars_c = set(g.nodes)
        sup = self.support(vars_c, dec)
        key = (frozenset(frozenset(c) for c in rest), sup)
        if key in self.memo:
            self.meter['memo_hits'] += 1
            return self.memo[key]
        saved = V16.MAX_CUT
        V16.MAX_CUT = self.max_cut
        try:
            cut = V16.balanced_cut(g) if g.number_of_nodes() > V16.SMALL else None
        finally:
            V16.MAX_CUT = saved
        if cut is None:
            core = V30.dpll_prove(rest)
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
            a = dict(new)
            a.update(zip(cut, bits))
            d = dict(dec)
            d.update(zip(cut, bits))
            s = self.node(list(rest) + [((v if b else -v),) for v, b in zip(cut, bits)], a, d)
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


def prove(src, max_cut=2, small=32, restrict=True):
    """Proof mode recurses down to components of <= `small` variables (V16 decides at 128)."""
    p = Prover(src, max_cut, restrict)
    saved = V16.SMALL
    V16.SMALL = small
    try:
        sup = p.node([tuple(c) for c in src], {})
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
    xs = [dict(name=x['name'], family=x['family'], raw=x['raw']) for x in V16.inputs() if x['family'].startswith('chain')]
    v13 = {r['name']: r for r in json.loads((V13.OUT / 'run.json').read_text())['rows']}
    xs += [dict(name=x['name'], family=x['family'], raw=x['raw']) for x in V13.inputs()[0]
           if x['family'] in ('sepchain_k16', 'sepchain_k32') and v13[x['name']]['truth'] is False]
    from experiments.measure_cnf_one_bit_bounds import oracle
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x in xs:
            src = [tuple(c) for c in R.physical_normalize([tuple(c) for c in x['raw']], Counter())]
            if oracle(src):
                continue
            t0 = time.process_time()
            lines, meter = prove(src)
            ok = V18.check(src, lines)[0] if lines else None
            mode = 'restricted'
            if not ok:
                lines, meter = prove(src, restrict=False)
                ok = V18.check(src, lines)[0] if lines else None
                mode = 'all_decisions'
            t1 = time.process_time()
            t2 = t1
            row = dict(name=x['name'], family=x['family'], variables=len({abs(l) for c in src for l in c}),
                       lines=len(lines) if lines else None, build_and_check=round(t1 - t0, 2),
                       mode=mode, accepted=ok, **dict(meter))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = Counter(accepted=sum(r['accepted'] is True for r in rows), inputs=len(rows))
    s['restricted'] = sum(r['mode'] == 'restricted' and r['accepted'] is True for r in rows)
    s['all_decisions_fallback'] = sum(r['mode'] == 'all_decisions' and r['accepted'] is True for r in rows)
    s['build_and_check_max'] = max(r['build_and_check'] for r in rows)
    s['within_8s'] = sum(r['accepted'] is True and r['build_and_check'] <= 8 for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(s), rows=rows), indent=1))
    print(json.dumps(dict(s), indent=1))


if __name__ == '__main__':
    main()
