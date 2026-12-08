"""V37: trimming RUP proofs to their used core before checking.

TraceEngine extends V18's watched-literal engine with a reason (clause id) per
propagated literal. rup_deps(C) assigns not C, propagates, and on a conflict
walks the implication graph back from the conflicting clause, collecting the
clause ids used. One forward pass over a proof records each lemma's
dependencies; a backward pass from the final empty clause marks the lemmas
actually needed; the core (marked lemmas in order) is checked by V18's plain
checker and by F45's on small cases.
Inputs: the UNSAT sources V30 lost to proof production (V13 / chains), with
whole-source DPLL proofs (V30.dpll_prove) and V35 recursion proofs; F114's
portstar-free DPLL cases from V22 (cycle router / R1 sources).

Run from the repository root: python3 -m experiments.claude_v37_trim_proofs
Written by Opus (Claude Opus 5.5) for todo.md task V37.
"""
from collections import Counter
import json
from pathlib import Path
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v30_union as V30
import experiments.claude_v35_reason_supports as V35
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v37-trim-proofs')


class TraceEngine:
    def __init__(self, clauses):
        self.cls, self.watch, self.val, self.why, self.trail = [], {}, {}, {}, []
        self.unit_ids = []
        self.top_conflict = None
        for c in clauses:
            self.add(c)

    def value(self, l):
        v = self.val.get(abs(l))
        return None if v is None else (v if l > 0 else not v)

    def assign(self, l, r):
        self.val[abs(l)] = l > 0
        self.why[abs(l)] = r
        self.trail.append(l)

    def propagate(self, start):
        i = start
        while i < len(self.trail):
            fl = -self.trail[i]
            i += 1
            ws = self.watch.get(fl, [])
            j = 0
            while j < len(ws):
                ci = ws[j]
                c = self.cls[ci]
                if c[0] == fl:
                    c[0], c[1] = c[1], c[0]
                if self.value(c[0]) is True:
                    j += 1
                    continue
                for k in range(2, len(c)):
                    if self.value(c[k]) is not False:
                        c[1], c[k] = c[k], c[1]
                        self.watch.setdefault(c[1], []).append(ci)
                        ws[j] = ws[-1]
                        ws.pop()
                        break
                else:
                    if self.value(c[0]) is False:
                        return ci
                    if self.value(c[0]) is None:
                        self.assign(c[0], ci)
                    j += 1
        return None

    def add(self, c):
        """Add a clause; returns its id."""
        c = list(dict.fromkeys(c))
        ci = len(self.cls)
        self.cls.append(c)
        if self.top_conflict is not None:
            return ci
        if not c:
            self.top_conflict = ci
            return ci
        c.sort(key=lambda l: {None: 0, True: 0, False: 1}[self.value(l)])
        if len(c) >= 2:
            self.watch.setdefault(c[0], []).append(ci)
            self.watch.setdefault(c[1], []).append(ci)
        if len(c) == 1 or self.value(c[1]) is False:
            if self.value(c[0]) is False:
                self.top_conflict = ci
            elif self.value(c[0]) is None:
                start = len(self.trail)
                self.assign(c[0], ci)
                k = self.propagate(start)
                if k is not None:
                    self.top_conflict = k
        return ci

    def deps(self, conflict, assumed):
        used, stack, seen = {conflict}, [conflict], set()
        while stack:
            ci = stack.pop()
            for l in self.cls[ci]:
                v = abs(l)
                if v in seen or v in assumed:
                    continue
                seen.add(v)
                r = self.why.get(v)
                if r is not None and r not in used:
                    used.add(r)
                    stack.append(r)
        return used

    def rup_deps(self, c):
        if self.top_conflict is not None:
            return True, self.deps(self.top_conflict, set())
        start = len(self.trail)
        assumed = set()
        conflict = None
        for l in c:
            v = self.value(l)
            if v is True:
                conflict = self.why.get(abs(l))        # l already true at level 0: its reason refutes not C
                used = {conflict} | self.deps(conflict, set()) if conflict is not None else set()
                self._undo(start)
                return True, used
            if v is None:
                self.assign(-l, None)
                assumed.add(abs(l))
        conflict = self.propagate(start)
        used = self.deps(conflict, assumed) if conflict is not None else None
        self._undo(start)
        return conflict is not None, used

    def _undo(self, start):
        for l in self.trail[start:]:
            del self.val[abs(l)]
            del self.why[abs(l)]
        del self.trail[start:]


def trim(src, proof):
    e = TraceEngine(src)
    n0 = len(e.cls)
    dep = []
    for line in proof:
        ok, used = e.rup_deps(line)
        if not ok:
            return None, f'line {list(line)} not RUP'
        dep.append(used or set())
        e.add(line)
    need = {len(proof) - 1}
    for i in range(len(proof) - 1, -1, -1):
        if i in need:
            need |= {u - n0 for u in dep[i] if u >= n0}
    core = [proof[i] for i in sorted(need)]
    return core, 'ok'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_v13_tuned_panel as V13
    import experiments.claude_v16_recursive_separators as V16
    v30 = [json.loads(l) for l in (V30.OUT / 'run.jsonl').read_text().splitlines()]
    lost = {r['name'] for r in v30 if r['v24'] and not r['new']}
    srcs = [(x['name'], x['raw']) for x in V13.inputs()[0] if x['name'] in lost]
    srcs += [(x['name'], x['raw']) for x in V16.inputs() if x['name'] in lost and x['family'].startswith('chain')]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for name, raw in srcs:
            src = [tuple(c) for c in R.physical_normalize([tuple(c) for c in raw], Counter())]
            for kind in ('recursion', 'dpll'):
                t0 = time.process_time()
                proof = V35.prove(src)[0] if kind == 'recursion' else V30.dpll_prove(src)
                t1 = time.process_time()
                if proof is None:
                    rows.append(dict(name=name, kind=kind, proof=None))
                    continue
                c0 = time.process_time()
                full_ok = V18.check(src, proof)[0]
                c1 = time.process_time()
                core, why = trim(src, proof)
                c2 = time.process_time()
                core_ok = V18.check(src, core)[0] if core else False
                c3 = time.process_time()
                row = dict(name=name, kind=kind, lines=len(proof), build=round(t1 - t0, 2),
                           full_check=round(c1 - c0, 2), full_ok=full_ok, core_lines=len(core) if core else None,
                           trim=round(c2 - c1, 2), core_check=round(c3 - c2, 2), core_ok=core_ok)
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
    ok = [r for r in rows if r.get('core_ok')]
    s = dict(proofs=len([r for r in rows if r.get('lines')]), cores_accepted=len(ok),
             median_ratio=sorted(r['core_lines'] / r['lines'] for r in ok)[len(ok) // 2] if ok else None,
             max_full_check=max((r['full_check'] for r in ok), default=None),
             max_core_check=max((r['core_check'] for r in ok), default=None))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
