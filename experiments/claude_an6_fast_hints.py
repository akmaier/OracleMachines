"""AN6: a watch-literal hint generator (AL7's hint semantics; array-indexed literals and two watched literals, after
verify_rup_array) -- M7's hint generation from 727 s (AL7) to under 60 s, with hinted certificates that
verify_certificate_v13_hints accepts.
Clause ids are the hinted checker's: source clauses 1..m in order, then the definition clauses (V13.def_clauses), then
each proof line. Every assigned literal keeps its reason id (level-0 units included); per line the negated literals
are assumed, propagated to the first conflict, the conflict's antecedents collected in trail order, the assumptions
undone. Repeated literals count once; tautological clauses are never reasons.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an6_fast_hints
Written by Opus (Claude Opus 5.5) for todo.md task AN6.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13          # noqa: E402
import verify_certificate_v13_hints as V13H   # noqa: E402

OUT = Path('experiments/results/an6-fast-hints')


def hint_fast(clauses, defs, proof):
    extra, _ = V13.def_clauses(clauses, defs)
    base = [list(dict.fromkeys(c)) for c in clauses] + [list(dict.fromkeys(c)) for c in extra]
    nv = max([abs(l) for c in base for l in c] + [abs(l) for c in proof for l in c] + [1])
    N = 2 * nv + 2
    li = lambda l: 2 * l if l > 0 else -2 * l + 1
    val = [0] * N
    reason = [0] * N                          # by literal index of the true literal: clause id
    pos = [0] * N                             # trail position of the true literal
    watch = [[] for _ in range(N)]
    cls = {}                                  # id -> literal-index list (watched order)
    trail = []

    def assign(x, cid):
        val[x], val[x ^ 1] = 1, -1
        reason[x] = cid
        pos[x] = len(trail)
        trail.append(x)

    def propagate(head):
        while head < len(trail):
            f = trail[head] ^ 1
            head += 1
            ws = watch[f]
            i = 0
            while i < len(ws):
                cid = ws[i]
                c = cls[cid]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                if val[c[0]] == 1:
                    i += 1
                    continue
                for k in range(2, len(c)):
                    if val[c[k]] != -1:
                        c[1], c[k] = c[k], c[1]
                        watch[c[1]].append(cid)
                        ws[i] = ws[-1]
                        ws.pop()
                        break
                else:
                    if val[c[0]] == -1:
                        return cid
                    assign(c[0], cid)
                    i += 1
        return None

    inconsistent = [None]

    def add(cid, lits):
        if inconsistent[0] is not None:
            return
        c = [li(l) for l in lits]
        s = set(c)
        if any(x ^ 1 in s for x in c):
            return
        if len(c) == 1:
            x = c[0]
            if val[x] == -1:
                inconsistent[0] = cid
                return
            if val[x] == 0:
                head = len(trail)
                assign(x, cid)
                k = propagate(head)
                if k is not None:
                    inconsistent[0] = k
            return
        c.sort(key=lambda x: val[x] == -1)
        cls[cid] = c
        watch[c[0]].append(cid)
        watch[c[1]].append(cid)
        if val[c[0]] == 0 and val[c[1]] == -1:          # unit under the current level-0 assignment
            head = len(trail)
            assign(c[0], cid)
            k = propagate(head)
            if k is not None:
                inconsistent[0] = k
        elif val[c[0]] == -1:
            inconsistent[0] = cid

    def antecedents(conflict, assumed=frozenset()):
        need, stack, seen = set(), [x for x in cls_or_unit(conflict)], set(assumed)
        while stack:
            x = stack.pop()
            t = x ^ 1 if val[x] == -1 else x                   # the true literal of this variable
            if t in seen:
                continue
            seen.add(t)
            r = reason[t]
            if r and r not in need:
                need.add(r)
                stack += [y for y in cls_or_unit(r) if (y ^ 1) != t and y != t]
        return sorted(need, key=lambda r: pos[next(y for y in cls_or_unit(r) if val[y] == 1 and reason[y] == r)]) + [conflict]

    lits_of = {}

    def cls_or_unit(cid):
        return lits_of[cid]

    for i, c in enumerate(base, start=1):
        lits_of[i] = [li(l) for l in c]
        add(i, c)
    out = []
    nid = len(base) + 1
    for C in proof:
        Cu = list(dict.fromkeys(C))
        if inconsistent[0] is not None:
            H = antecedents(inconsistent[0], frozenset(li(l) ^ 1 for l in Cu))
        else:
            mark = len(trail)
            true0 = next((li(l) for l in Cu if val[li(l)] == 1), None)
            if true0 is not None:
                # a literal already true at level 0: the checker assumes it false, and its level-0 reason clause is then
                # the conflict (its other literals false via their own reasons)
                H = antecedents(reason[true0], frozenset(li(l) ^ 1 for l in Cu))
                out.append([list(C), H])
                if C:
                    lits_of[nid] = [li(l) for l in Cu]
                    add(nid, Cu)
                nid += 1
                continue
            for l in Cu:
                x = li(l)
                if val[x] == 0:
                    assign(x ^ 1, 0)
            k = propagate(mark)
            if k is None:
                raise AssertionError(f'line not RUP: {C}')
            H = antecedents(k, frozenset(li(l) ^ 1 for l in Cu))   # the checker assumes these directly
            while len(trail) > mark:
                x = trail.pop()
                val[x] = val[x ^ 1] = 0
                reason[x] = 0
        out.append([list(C), H])
        if C:
            lits_of[nid] = [li(l) for l in Cu]
            add(nid, Cu)
        nid += 1
    return out


def main():
    import experiments.claude_ai8_mycielski_lift as AI8
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(3, 8):
        cnf, defs, proof = AI8.certificate(i)
        cl = [tuple(c) for c in cnf]
        t = time.process_time()
        hp = hint_fast(cl, defs, proof)
        gen = time.process_time() - t
        t = time.process_time()
        ok, why = V13H.check_hinted(cl, dict(defs=defs, proof=hp))
        chk = time.process_time() - t
        r = dict(graph=f'M{i}', lines=len(proof), hints=sum(len(h) for _, h in hp), gen_cpu=round(gen, 2), hinted_check=[bool(ok), why, round(chk, 3)])
        rows.append(r)
        print(json.dumps(r), flush=True)
    al7 = json.loads(Path('experiments/results/al7-hinted-v13/run.json').read_text())['rows']
    s = dict(rows=rows, al7_gen_cpu={r['graph']: r['hint_gen_cpu'] for r in al7}, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
