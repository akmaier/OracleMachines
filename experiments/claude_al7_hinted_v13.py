"""AL7: hinted (LRAT-style) lemmas for AI8's Mycielski certificates -- verifier/verify_certificate_v13_hints.py checks
M7 under 10 s?  Hints are produced from AI8's certificates by unit propagation with reason tracking (per line: assume
the negation, propagate over all clauses with smaller ids until the first conflict, keep the antecedents the conflict
depends on, in trail order, then the conflict clause). Compared: v13 (check_rup), v13 + array checker (AK9) and the
hinted checker on M3 .. M7 (in-process, best of 2), plus tampers of the hinted certificate (definition op flipped, a
source edge clause removed -- ids shift --, a hint dropped, a line's literal dropped, the last line dropped) with v13's
verdict on the corresponding unhinted tamper where one exists.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al7_hinted_v13
Written by Opus (Claude Opus 5.5) for todo.md task AL7.
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13            # noqa: E402
import verify_certificate_v13_array as V13A     # noqa: E402
import verify_certificate_v13_hints as V13H     # noqa: E402

OUT = Path('experiments/results/al7-hinted-v13')


def hint(clauses, defs, proof):
    extra, _ = V13.def_clauses(clauses, defs)
    db = [None] + [list(dict.fromkeys(c)) for c in clauses] + [list(dict.fromkeys(c)) for c in extra]   # repeated literals once
    occ = defaultdict(list)
    for i in range(1, len(db)):
        for l in db[i]:
            occ[l].append(i)
    out = []
    unit_ids = [i for i in range(1, len(db)) if len(db[i]) == 1]
    for C in proof:
        val, reason, trail = {}, {}, []
        for l in C:
            val[abs(l)] = l < 0
            trail.append(abs(l))
        conflict, head, pending = None, 0, [-l for l in C]
        for i in unit_ids:                                       # database units hold at level 0
            l = db[i][0]
            a = val.get(abs(l))
            if a is None:
                val[abs(l)] = l > 0
                reason[abs(l)] = i
                trail.append(abs(l))
                pending.append(l)
            elif a != (l > 0):
                conflict = i
                break
        while conflict is None and head < len(pending):
            x = pending[head]
            head += 1
            for ci in occ[-x]:
                unit, sat = None, False
                n = 0
                for l in db[ci]:
                    a = val.get(abs(l))
                    if a is None:
                        n += 1
                        unit = l
                        if n > 1:
                            break
                    elif a == (l > 0):
                        sat = True
                        break
                if sat or n > 1:
                    continue
                if n == 0:
                    conflict = ci
                    break
                val[abs(unit)] = unit > 0
                reason[abs(unit)] = ci
                trail.append(abs(unit))
                pending.append(unit)
        if conflict is None:
            raise AssertionError(f'line not RUP: {C}')
        need, stack = set(), [abs(l) for l in db[conflict]]
        seen = set()
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            r = reason.get(v)
            if r is not None and r not in need:
                need.add(r)
                stack += [abs(l) for l in db[r] if abs(l) != v]
        pos = {v: k for k, v in enumerate(trail)}
        H = sorted(need, key=lambda r: pos[next(abs(l) for l in db[r] if reason.get(abs(l)) == r)]) + [conflict]
        out.append([list(C), H])
        if C:
            db.append(list(dict.fromkeys(C)))
            for l in C:
                occ[l].append(len(db) - 1)
            if len(C) == 1:
                unit_ids.append(len(db) - 1)
    return out


def timed(f, *a):
    best = None
    for _ in range(2):
        t = time.process_time()
        r = f(*a)
        c = time.process_time() - t
        best = (r, c) if best is None or c < best[1] else best
    return best


def main():
    import experiments.claude_ai8_mycielski_lift as AI8
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    keep = None
    for i in range(3, 8):
        cnf, defs, proof = AI8.certificate(i)
        cl = [tuple(c) for c in cnf]
        t = time.process_time()
        hp = hint(cl, defs, proof)
        gen = time.process_time() - t
        a, ta = timed(V13.check_extended, cl, dict(defs=defs, proof=proof))
        b, tb = timed(V13A.check_extended, cl, dict(defs=defs, proof=proof))
        c, tc = timed(V13H.check_hinted, cl, dict(defs=defs, proof=hp))
        r = dict(graph=f'M{i}', lines=len(proof), hints=sum(len(h) for _, h in hp), hint_gen_cpu=round(gen, 2),
                 v13=[bool(a[0]), round(ta, 3)], array=[bool(b[0]), round(tb, 3)], hinted=[bool(c[0]), round(tc, 3)],
                 speedup_vs_v13=round(ta / max(tc, 1e-6), 1))
        rows.append(r)
        print(json.dumps(r), flush=True)
        if i == 6:
            keep = (cl, defs, hp)
    cl, defs, hp = keep
    T = {}
    d = json.loads(json.dumps(defs)); d[0][1] = 'or'; T['definition_op_flipped'] = (cl, d, hp)
    edge = next(j for j, c in enumerate(cl) if len(c) == 2 and (abs(c[0]) - 1) // 5 != (abs(c[1]) - 1) // 5)
    T['edge_clause_removed'] = (cl[:edge] + cl[edge + 1:], defs, hp)
    h2 = json.loads(json.dumps(hp)); k = next(j for j, (C, H) in enumerate(h2) if len(H) > 1); h2[k][1] = h2[k][1][1:]; T['hint_dropped'] = (cl, defs, h2)
    h2 = json.loads(json.dumps(hp)); k = next(j for j, (C, H) in enumerate(h2) if len(C) > 2); h2[k][0] = h2[k][0][1:]; T['line_literal_dropped'] = (cl, defs, h2)
    T['last_line_dropped'] = (cl, defs, hp[:-1])
    tam = {}
    for k, (c, d, p) in T.items():
        r = V13H.check_hinted(c, dict(defs=d, proof=p))
        tam[k] = [bool(r[0]), r[1]]
        print(k, tam[k], flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, tamper=tam, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
