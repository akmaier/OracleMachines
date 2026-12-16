"""AD8: AC9 follow-ups -- buffer-class merging for blind interface recovery, and a miter instead of pin enumeration.

(1) Interface recovery modulo buffers. On a signed-shuffled Tseitin fragment, equivalence pairs (u v -w), (-u v w) are
merged into classes (union-find over the binary-equivalence graph). A class is an INPUT class when no member is defined
by a gate with >= 2 inputs (AC9.recover's AND / OR definitions with |inputs| >= 2); the output is AC9.recover's
undefined-unused gate. Recovery is correct when the input classes are exactly the classes of the planted inputs (each
planted input in its own input class, and no other input class). AC9's 25 shuffle controls (P_n, C_n with chords,
n = 5..9) are rerun.
(2) Miter. For fragments A(G) (direct) and B(G, C) (cover) over shared inputs v_1..v_n with outputs o_A, o_B renamed
apart, the miter is A + B + (o_A v o_B) + (-o_A v -o_B): UNSAT iff the projections agree (Tseitin fragments are
functional). V89 CDCL decides it; an UNSAT answer's learned-clause proof is checked by check_rup on the miter; a SAT
answer's model restricted to v is a distinguishing pin and is re-checked by evaluating both circuits. Graphs: P_n and
C_n with chord (1, 3) (cover holds) and chord (0, 2) (cover fails), n = 5..30; pin enumeration (AC9) is run alongside
up to n = 12 for agreement and cost.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad8_buffer_miter
Written by Opus (Claude Opus 5.5) for todo.md task AD8.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_ac9_fragment_interfaces as A

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/ad8-buffer-miter')


def classes(cl):
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x
    bins = {frozenset(c) for c in cl if len(c) == 2}
    for c in bins:
        u, w = tuple(c)
        if frozenset((-u, -w)) in bins:                   # (u v w) and (-u v -w): u <-> -w, i.e. |u| ~ |w|
            parent[find(abs(u))] = find(abs(w))
    return find


def recover_classes(cl):
    defs, inputs, outs = A.recover(cl)
    find = classes(cl)
    allv = {abs(l) for c in cl for l in c}
    multi = {v for v, (_, xs) in defs.items() if len(xs) >= 2}
    cls = {}
    for v in allv:
        cls.setdefault(find(v), set()).add(v)
    inp = [frozenset(m) for m in cls.values() if not (m & multi)]
    return inp, outs


def interface_controls():
    rows = []
    for n in range(5, 10):
        path = [(i, i + 1) for i in range(n - 1)]
        cyc = path + [(n - 1, 0)]
        C = set(range(1, n, 2))
        cC = C | ({0} if n % 2 else set())
        for name, E, Cv in ((f'P{n}', path, C), (f'P{n}+chord(1,3)', path + [(1, 3)], C), (f'P{n}+chord(0,2)', path + [(0, 2)], C),
                            (f'C{n}', cyc, cC), (f'C{n}+chord(0,2)', cyc + [(0, 2)], cC)):
            cb, nb = A.cover(n, E, Cv)
            sb, ren = A.shuffle(cb, nb, f'ac9:{name}')
            planted = [abs(ren[i]) for i in range(1, n + 1)]
            _, inputs, _ = A.recover(sb)
            inp, outs = recover_classes(sb)
            ok = (len(inp) == n and all(sum(p in c for c in inp) == 1 for p in planted)
                  and all(any(p in c for p in planted) for c in inp) and outs == [abs(ren[n + 1])])
            rows.append(dict(graph=name, ac9_blind_inputs=sorted(inputs) == sorted(planted), merged_ok=ok,
                             classes_with_buffer=sum(len(c) > 1 for c in inp)))
    return rows


def miter(n, E, C):
    ca, na = A.direct(n, E)
    cb, nb = A.cover(n, E, C)
    off = na
    sh = lambda l: l if abs(l) <= n else (1 if l > 0 else -1) * (abs(l) + off)   # B's internal + output shifted
    cb2 = [tuple(sh(l) for l in c) for c in cb]
    oa, ob = n + 1, n + 1 + off
    return ca + cb2 + [(oa, ob), (-oa, -ob)], oa, ob


def eval_circuits(n, E, C, v):
    direct = any(v[u] and v[w] for u, w in E)
    groups = {}
    for u, w in E:
        if u in C:
            groups.setdefault(u, []).append(w)
        elif w in C:
            groups.setdefault(w, []).append(u)
    cover = any(v[c] and any(v[x] for x in xs) for c, xs in groups.items())
    return direct, cover


def miter_rows():
    import experiments.claude_v89_fast_cdcl as V89
    rows = []
    for n in list(range(5, 13)) + [16, 20, 24, 30]:
        path = [(i, i + 1) for i in range(n - 1)]
        cyc = path + [(n - 1, 0)]
        C = set(range(1, n, 2))
        cC = C | ({0} if n % 2 else set())
        for name, E, Cv in ((f'P{n}+chord(1,3)', path + [(1, 3)], C), (f'P{n}+chord(0,2)', path + [(0, 2)], C),
                            (f'C{n}', cyc, cC), (f'C{n}+chord(0,2)', cyc + [(0, 2)], cC)):
            mcnf, oa, ob = miter(n, E, Cv)
            t0 = time.process_time()
            st, ev = V89.cdcl([list(c) for c in mcnf], Counter())
            t_solve = time.process_time() - t0
            t0 = time.process_time()
            if st == 'UNSAT':
                ok = bool(VC.check_rup(VC.normalize([list(c) for c in mcnf]), ev)[0])
                pin = None
            else:
                v = [bool(ev.get(i + 1, False)) for i in range(n)]
                d, c = eval_circuits(n, E, Cv, v)
                ok = d != c
                pin = ''.join('1' if b else '0' for b in v)
            t_chk = time.process_time() - t0
            row = dict(graph=name, n=n, is_cover=A.is_cover(E, Cv), miter=st, checked=ok, pin=pin, clauses=len(mcnf),
                       solve_cpu=round(t_solve, 4), check_cpu=round(t_chk, 4), lines=len(ev) if st == 'UNSAT' else None)
            if n <= 12:
                t0 = time.process_time()
                ra = A.relation(*A.direct(n, E), [(i, 1) for i in range(1, n + 2)])
                rb = A.relation(*A.cover(n, E, Cv), [(i, 1) for i in range(1, n + 2)])
                row['pins_agree'] = (ra == rb) == (st == 'UNSAT')
                row['pins_cpu'] = round(time.process_time() - t0, 4)
            rows.append(row)
            print(json.dumps(row), flush=True)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ic = interface_controls()
    mr = miter_rows()
    s = dict(interface=dict(n=len(ic), ac9_blind_ok=sum(r['ac9_blind_inputs'] for r in ic), merged_ok=sum(r['merged_ok'] for r in ic),
                            with_buffer_class=sum(r['classes_with_buffer'] > 0 for r in ic)),
             miter=dict(n=len(mr), correct=sum(r['checked'] and (r['miter'] == 'UNSAT') == r['is_cover'] for r in mr),
                        unsat_checked=sum(r['miter'] == 'UNSAT' and r['checked'] for r in mr),
                        sat_with_distinguishing_pin=sum(r['miter'] == 'SAT' and r['checked'] for r in mr),
                        pins_agree=sum(r.get('pins_agree') is True for r in mr), pins_compared=sum('pins_agree' in r for r in mr),
                        max_solve_check_cpu=max(r['solve_cpu'] + r['check_cpu'] for r in mr),
                        at_n30=[(r['graph'], r['miter'], r['solve_cpu'], r['check_cpu']) for r in mr if r['n'] == 30],
                        pins_vs_miter_n12=[(r['graph'], r['pins_cpu'], round(r['solve_cpu'] + r['check_cpu'], 4)) for r in mr if r['n'] == 12]),
             interface_rows=ic)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    (OUT / 'miter.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in mr))
    print(json.dumps({k: v for k, v in s.items() if k != 'interface_rows'}, indent=1))


if __name__ == '__main__':
    main()
