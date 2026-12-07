"""R3: two levels of backdoor branching to Horn/Krom terminals, with decomposition, on the 61 misses.

Inputs: the 57 historical misses and 4 random controls of B1/B3 (archive 978
first), physically normalized. All are pure 3-CNF with 32-100 variables.

Frozen ordering: variables by descending occurrence count, ties by smaller
variable id. Each branch assigns one literal, then runs complete unit
propagation (queue based). A propagation conflict CLOSES the branch.

Terminal test on a residual (after propagation):
  * whole:      every clause has width <= 2 (Krom) or <= 1 positive literal (Horn);
  * decomposed: every connected component of the residual's primal graph is
                Krom or Horn on its own (mixed classes allowed).
Krom components are decided by 2-SAT (SCC), giving a model or an implication
contradiction x -> -x -> x. Horn components without unit clauses are satisfied
by all-false (each clause keeps a negative literal); with units, minimal-model
propagation.

Arms, each charged against ten CPU seconds per input (unsuccessful search included):
  * depth1:            some v with both branches terminal or closed;
  * depth2:            a strong backdoor TREE of depth <= 2 (v1 at the root,
                       per-branch second variable), decomposed terminal;
  * depth2_whole:      identical branching, whole-residual terminal (no decomposition);
  * weak_sat:          first leaf within depth 2 whose terminal is SAT (a weak
                       backdoor; decides SAT only).
SAT: leaf assignment + propagation + terminal model, default false, checked on
every original clause. UNSAT: every leaf is closed or a refuted Krom component;
each leaf is replayed from the original clauses (restriction, independent
propagation, re-derived implication edges) and Z3-checked.

Run from the repository root: python3 -m experiments.claude_r3_backdoor_depth_two
Written by Opus (Claude Opus 5.5) for todo.md task R3.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import time

import experiments.cnf_two_center_router as R
from experiments.measure_cnf_complementary_bounds import HISTORICAL_ROWS
from experiments.measure_cnf_one_bit_bounds import REPORT, oracle, scaling_source, source_hash

BUDGET = 10.0


class Budget(Exception):
    pass


def load_inputs():
    data = REPORT.read_bytes()
    base = json.loads(HISTORICAL_ROWS.read_bytes())['historical']
    assert sha256(data).hexdigest() == base['archive_sha256']
    cases = json.loads(data)['cases']
    inputs = [('archive', r['id'], r['sat'], cases[r['id']]['source']) for r in base['archive'] if r['union'] is None]
    inputs += [('random', r['id'], r['sat'], scaling_source(100, r['id'])) for r in base['random']]
    assert len(inputs) == 61
    inputs.sort(key=lambda x: (x[1] != 978, x[0], x[1]))
    return inputs


class Formula:
    def __init__(self, cnf):
        self.cnf = [tuple(c) for c in cnf]
        self.occ = defaultdict(list)
        for k, c in enumerate(self.cnf):
            for l in c:
                self.occ[l].append(k)
        count = Counter(abs(l) for c in self.cnf for l in c)
        self.order = sorted(count, key=lambda v: (-count[v], v))

    def propagate(self, lits, meter):
        """Unit propagation from the given literals. Returns (assignment, None) or (None, conflict clause)."""
        val = {}
        queue = list(lits)
        while queue:
            l = queue.pop()
            if abs(l) in val:
                if val[abs(l)] != (l > 0):
                    return None, ('assumption', l)
                continue
            val[abs(l)] = l > 0
            for k in self.occ[-l]:
                c = self.cnf[k]
                meter['literal_visits'] += len(c)
                free, sat = [], False
                for m in c:
                    if abs(m) in val:
                        if val[abs(m)] == (m > 0):
                            sat = True
                            break
                    else:
                        free.append(m)
                if sat:
                    continue
                if not free:
                    return None, k
                if len(free) == 1:
                    queue.append(free[0])
        return val, None

    def residual(self, val, meter):
        out = []
        for c in self.cnf:
            meter['literal_visits'] += len(c)
            if any(abs(l) in val and val[abs(l)] == (l > 0) for l in c):
                continue
            out.append(tuple(l for l in c if abs(l) not in val))
        return out


def components(cnf):
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for c in cnf:
        vs = [abs(l) for l in c]
        for v in vs[1:]:
            parent[find(v)] = find(vs[0])
        find(vs[0])
    out = defaultdict(list)
    for c in cnf:
        out[find(abs(c[0]))].append(c)
    return list(out.values())


def kind(cnf):
    if all(len(c) <= 2 for c in cnf):
        return 'krom'
    if all(sum(l > 0 for l in c) <= 1 for c in cnf):
        return 'horn'
    return None


def two_sat(cnf):
    """Returns (model, None) or (None, (x, forward, backward)) with literal paths."""
    adj = defaultdict(list)
    for c in cnf:
        a, b = (c[0], c[0]) if len(c) == 1 else c
        adj[-a].append(b)
        adj[-b].append(a)
    nodes = sorted({l for c in cnf for v in c for l in (v, -v)})
    index, low, on, stack, comp = {}, {}, set(), [], {}
    counter, cid = 0, 0
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(adj[root]))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            w = next(it, None)
            if w is None:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    while True:
                        x = stack.pop()
                        on.discard(x)
                        comp[x] = cid
                        if x == v:
                            break
                    cid += 1
            elif w not in index:
                index[w] = low[w] = counter
                counter += 1
                stack.append(w)
                on.add(w)
                work.append((w, iter(adj[w])))
            elif w in on:
                low[v] = min(low[v], index[w])
    for l in nodes:
        if l > 0 and comp[l] == comp[-l]:
            return None, (l, bfs(adj, l, -l), bfs(adj, -l, l))
    # Tarjan numbers SCCs in reverse topological order: pick the literal whose SCC comes later topologically.
    return {abs(l): comp[l] < comp[-l] for l in nodes if l > 0}, None


def bfs(adj, s, t):
    prev = {s: None}
    queue = [s]
    for u in queue:
        if u == t:
            break
        for w in adj[u]:
            if w not in prev:
                prev[w] = u
                queue.append(w)
    out = [t]
    while prev[out[-1]] is not None:
        out.append(prev[out[-1]])
    return out[::-1]


def horn_model(cnf):
    val = {}
    changed = True
    while changed:
        changed = False
        for c in cnf:
            if any(val.get(abs(l), False) == (l > 0) for l in c):
                continue
            pos = [l for l in c if l > 0]
            if not pos:
                return None
            val[pos[0]] = True
            changed = True
    return val


def terminal(residual, decompose):
    """None if not terminal; else ('sat', model) or ('unsat', refutation)."""
    parts = components(residual) if decompose else [residual]
    model = {}
    for part in parts:
        k = kind(part)
        if k is None:
            return None
    for part in parts:
        if kind(part) == 'krom':
            m, ref = two_sat(part)
            if m is None:
                return 'unsat', dict(kind='krom', variable=ref[0], forward=ref[1], backward=ref[2])
        else:
            m = horn_model(part)
            if m is None:
                return 'unsat', dict(kind='horn')
        model.update(m)
    return 'sat', model


def leaf(F, lits, decompose, meter):
    meter['leaves'] += 1
    val, conflict = F.propagate(lits, meter)
    if val is None:
        return 'unsat', dict(kind='closed', assumptions=list(lits))
    res = F.residual(val, meter)
    t = terminal(res, decompose)
    if t is None:
        return None
    status, data = t
    if status == 'sat':
        model = dict(val)
        model.update(data)
        return 'sat', model
    return 'unsat', dict(data, assumptions=list(lits))


def search(F, depth, decompose, deadline, meter, weak=False):
    """Strong backdoor tree of depth <= depth (or first SAT leaf if weak). Returns (verdict, evidence)."""
    def check():
        if time.process_time() > deadline:
            raise Budget()

    def node(lits, d):
        """Return ('sat', model) / ('unsat', [leaves]) / None for this subtree of remaining depth d."""
        check()
        r = leaf(F, lits, decompose, meter)
        if r is not None:
            return r[0], (r[1] if r[0] == 'sat' else [r[1]])
        if d == 0:
            return None
        used = {abs(l) for l in lits}
        for v in F.order:
            if v in used:
                continue
            meter['branch_variables_tried'] += 1
            subs = []
            for lit in (v, -v):
                s = node(lits + [lit], d - 1)
                if s is not None and s[0] == 'sat':
                    return s
                subs.append(s)
            if not weak and all(s is not None for s in subs):
                return 'unsat', subs[0][1] + subs[1][1]
        return None
    try:
        out = node([], depth)
    except Budget:
        return 'budget', None
    if out is None:
        return 'declined', None
    if weak and out[0] == 'unsat':
        return 'declined', None
    return out


def replay_unsat(cnf, leaves):
    """Independent replay of every UNSAT leaf from the original clauses."""
    for lf in leaves:
        units = [(l,) for l in lf['assumptions']]
        assert not oracle(list(cnf) + units)
        if lf['kind'] == 'krom':
            # Each implication edge a -> b must come from an original clause reduced to (-a v b) under propagation.
            F = Formula(cnf)
            val, _ = F.propagate(lf['assumptions'], Counter())
            res = {frozenset(c) for c in F.residual(val, Counter())}
            for path in (lf['forward'], lf['backward']):
                for a, b in zip(path, path[1:]):
                    assert frozenset((-a, b)) in res or (a == -b and frozenset((b,)) in res)
    return True


def main():
    rows = []
    summary = Counter()
    for panel, i, sat, raw in load_inputs():
        cnf = R.physical_normalize(raw, Counter())
        F = Formula(cnf)
        row = dict(panel=panel, id=i, sat=sat, sha256=source_hash(cnf), variables=len(F.order), clauses=len(cnf))
        for arm, depth, decompose, weak in (('depth1', 1, True, False), ('depth2', 2, True, False),
                                            ('depth2_whole', 2, False, False), ('weak_sat', 2, True, True)):
            meter = Counter()
            t0 = time.process_time()
            verdict, ev = search(F, depth, decompose, t0 + BUDGET, meter, weak=weak)
            cpu = time.process_time() - t0
            if verdict == 'sat':
                assert sat and all(any(ev.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
            elif verdict == 'unsat':
                assert not sat and replay_unsat(cnf, ev)
            row[arm] = dict(verdict=verdict, cpu=round(cpu, 3), **dict(meter))
            summary[f'{arm}|{verdict}'] += 1
            summary[f'{arm}|max_leaves'] = max(summary[f'{arm}|max_leaves'], meter['leaves'])
        rows.append(row)
        print(json.dumps(row), flush=True)
    print(json.dumps(dict(summary=dict(sorted(summary.items())), rows=rows), indent=1))


if __name__ == '__main__':
    main()
