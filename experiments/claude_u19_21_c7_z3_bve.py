"""U19-21: the 10 C7 sources T19-13 left open (w6:03161, z3-UNSAT unchecked; 9 z3-unknown at 120 s; V89 timeout at
3,600 s each), with two further attempts per source, each in its own subprocess (three sources at a time):
  z3     z3 (python API 5.5, SolverFor('QF_FD'), from_file on the DIMACS bytes) with a 1,800 s timeout and its own DRAT
         log (sat.drat.file). SAT: model checked on every clause. UNSAT: verdict recorded as z3's; then the log is
         tried as a checked artifact: z3 renumbers variables, so a bijection taking its 'i' (input) lines onto the
         source's clauses (as a multiset of sorted clauses) is found by colour refinement and verified exactly (iso);
         the lemmas are mapped through it (fresh variables moved out of range), deletions are ignored (they never make a RUP step fail), and the added
         lemmas plus the empty clause go to verify_rup_array.check_rup on the source. RAT lemmas or lemmas over fresh
         variables would be rejected there; the reason is recorded. (Smoke test on w6:03085, z3-UNSAT in 4.6 s: all
         37,967 mapped lemmas RUP, but the empty clause is not -- z3's log alone does not close the refutation.)
  bve    bounded variable elimination (a variable is eliminated when its non-tautological resolvents are at most its
         occurrences and each has at most 30 literals; cheapest occurrence product first; to a fixpoint), then V89 on
         the reduced formula in a 1,800 s slice. UNSAT: the certificate is the resolvents in elimination order (each
         RUP: with the resolvent false its two parents become units v and -v) followed by V89's proof, checked by
         verify_rup_array on the ORIGINAL source. SAT: the model is extended through the eliminated variables in
         reverse order and checked on every original clause.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_21_c7_z3_bve SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-21.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/u19-21-c7-z3-bve')
CAP = int(os.environ.get('U19_21_CAP', 1800))         # 1,800 s; the variable only for smoke tests


def read(path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    return [list(c) for c in VM.read_dimacs(Path(path).read_bytes())]


def iso(A, B):
    """a variable bijection pi with {pi(c) : c in B} = A as multisets of sorted clauses (pi applied by sign), or None:
    colour refinement on the variable / clause incidence (signs kept), individualising one variable of the smallest
    non-singleton class (the same colour in both) when stable; the result is verified, so any map returned is exact."""
    from collections import Counter

    def refine(cls, col):
        while True:
            cc = [hash((len(c), tuple(sorted((l > 0, col[abs(l)]) for l in c)))) for c in cls]
            sig = {}
            for c, h in zip(cls, cc):
                for l in c:
                    sig.setdefault(abs(l), []).append((l > 0, h))
            new = {v: hash((col[v], tuple(sorted(s)))) for v, s in sig.items()}
            if len(set(new.values())) == len(set(col.values())):
                return new
            col = new
    va, vb = {abs(l) for c in A for l in c}, {abs(l) for c in B for l in c}
    if len(va) != len(vb) or len(A) != len(B):
        return None
    ca, cb = refine(A, {v: 0 for v in va}), refine(B, {v: 0 for v in vb})
    for _ in range(len(va) + 1):
        ga, gb = {}, {}
        for v, h in ca.items():
            ga.setdefault(h, []).append(v)
        for v, h in cb.items():
            gb.setdefault(h, []).append(v)
        if Counter({h: len(x) for h, x in ga.items()}) != Counter({h: len(x) for h, x in gb.items()}):
            return None
        open_ = [h for h, x in ga.items() if len(x) > 1]
        if not open_:
            pi = {gb[h][0]: ga[h][0] for h in ga}
            m = lambda c: tuple(sorted(pi[abs(l)] * (1 if l > 0 else -1) for l in c))
            return pi if Counter(m(c) for c in B) == Counter(tuple(sorted(c)) for c in A) else None
        h = min(open_, key=lambda h: (len(ga[h]), h))
        ca[ga[h][0]] = hash(('ind', h))
        cb[gb[h][0]] = hash(('ind', h))
        ca, cb = refine(A, ca), refine(B, cb)
    return None


def z3_child(path, drat):
    import time
    import z3
    sys.path.insert(0, 'verifier')
    import verify_rup_array as VRA
    cnf = read(path)
    z3.set_param('sat.drat.file', drat)
    s = z3.SolverFor('QF_FD')
    s.set('timeout', CAP * 1000)
    s.from_file(path)
    t = time.process_time()
    r = s.check()
    out = dict(z3=str(r), cpu=round(time.process_time() - t, 1))
    if r == z3.sat:
        m = s.model()
        val = {int(d.name()[2:]): z3.is_true(m[d]) for d in m.decls() if d.name().startswith('k!')}
        out['checked'] = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    elif r == z3.unsat:
        inputs, adds = [], []
        with open(drat) as f:
            for ln in f:
                p = ln.split()
                if not p:
                    continue
                if p[0] == 'i':
                    inputs.append([int(x) for x in p[1:-1]])
                elif p[0] != 'd':
                    adds.append([int(x) for x in p[:-1]])
        out.update(drat_inputs=len(inputs), drat_lemmas=len(adds), drat_bytes=os.path.getsize(drat))
        from collections import Counter
        t = time.process_time()
        pi = iso(cnf, inputs)
        out.update(drat_inputs_match=pi is not None, iso_cpu=round(time.process_time() - t, 1))
        if pi is not None:
            fresh = [l for c in adds for l in c if abs(l) not in pi]
            m = lambda c: [pi[abs(l)] * (1 if l > 0 else -1) if abs(l) in pi else l + (1 << 40) * (1 if l > 0 else -1) for l in c]
            out['drat_fresh_literals'] = len(fresh)
            t = time.process_time()
            ok, why, _ = VRA.check_rup(cnf, [m(c) for c in adds] + [[]])
            out.update(drat_checked=bool(ok), drat_reason=why, check_cpu=round(time.process_time() - t, 1))
    try:
        os.remove(drat)
    except OSError:
        pass
    print(json.dumps(out), flush=True)


def bve(cnf, max_len=30):
    from collections import defaultdict
    clauses = {i: tuple(c) for i, c in enumerate(cnf)}
    occ = defaultdict(set)
    for i, c in clauses.items():
        for l in c:
            occ[l].add(i)
    nxt = len(clauses)
    resolvents, elim = [], []
    changed = True
    while changed:
        changed = False
        for v in sorted({abs(l) for l in occ if occ[l] or occ[-l]}, key=lambda v: len(occ[v]) * len(occ[-v])):
            P, N = list(occ[v]), list(occ[-v])
            if not P and not N:
                continue
            res = []
            ok = True
            for i in P:
                for j in N:
                    r = set(clauses[i]) - {v} | set(clauses[j]) - {-v}
                    if any(-l in r for l in r):
                        continue
                    if len(r) > max_len:
                        ok = False
                        break
                    res.append(tuple(sorted(r)))
                    if len(res) > len(P) + len(N):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            res = list(dict.fromkeys(res))
            elim.append((v, [clauses[i] for i in P + N]))
            for i in P + N:
                for l in clauses[i]:
                    occ[l].discard(i)
                del clauses[i]
            for r in res:
                resolvents.append(list(r))
                clauses[nxt] = r
                for l in r:
                    occ[l].add(nxt)
                nxt += 1
            changed = True
    return [list(c) for c in clauses.values()], resolvents, elim


def bve_child(path):
    import time
    from collections import Counter
    sys.path.insert(0, 'verifier')
    import verify_rup_array as VRA
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    cnf = read(path)
    t = time.process_time()
    red, resolvents, elim = bve(cnf)
    out = dict(vars=len({abs(l) for c in cnf for l in c}), clauses=len(cnf), eliminated=len(elim), reduced_clauses=len(red),
               reduced_vars=len({abs(l) for c in red for l in c}), resolvents=len(resolvents), bve_cpu=round(time.process_time() - t, 1))
    print(json.dumps(out), flush=True)
    t = time.process_time()
    if any(len(c) == 0 for c in red):
        r = ('UNSAT', [])
    else:
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in red], Counter()), float(CAP))
        except V93.Slice:
            r = None
    out.update(v89=r[0] if r else 'timeout', v89_cpu=round(time.process_time() - t, 1))
    if r and r[0] == 'UNSAT':
        proof = resolvents + [list(c) for c in r[1]]
        t = time.process_time()
        ok, why, _ = VRA.check_rup(cnf, proof if proof and proof[-1] == [] else proof + [[]])
        out.update(lines=len(proof), checked=bool(ok), reason=why, check_cpu=round(time.process_time() - t, 1))
    elif r and r[0] == 'SAT':
        val = dict(r[1])
        for v, cls in reversed(elim):
            val[v] = False
            if not all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cls):
                val[v] = True
        out['checked'] = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    print(json.dumps(out), flush=True)


def one(item):
    sid, path, work = item
    res = dict(id=sid)
    for part, args in (('z3', ['z3', path, str(Path(work) / f"{sid.split(':')[1]}.drat")]), ('bve', ['bve', path])):
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_u19_21_c7_z3_bve', 'child'] + args, capture_output=True, text=True,
                            timeout=CAP * 4)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        res[part] = ev[-1] if ev else dict(error=pr.stderr[-400:])
    print(json.dumps(res), flush=True)
    return res


def main(scratch, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    rows = json.loads(Path('experiments/results/t19-13-long/run.json').read_text())
    sel = [r['id'] for r in rows if r['v89'] != 'UNSAT']
    items = [(s, str(Path(scratch) / 'w6' / 'src' / f"{s.split(':')[1]}.cnf"), work) for s in sel]
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, items))
    s = dict(load=os.getloadavg(), sources=len(out),
             z3=dict(__import__('collections').Counter(r['z3'].get('z3', 'error') for r in out)),
             z3_drat_checked=sum(bool(r['z3'].get('drat_checked')) for r in out),
             bve=dict(__import__('collections').Counter(r['bve'].get('v89', 'error') for r in out)),
             bve_checked=sum(bool(r['bve'].get('checked')) for r in out))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=out), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        z3_child(*sys.argv[3:]) if sys.argv[2] == 'z3' else bve_child(*sys.argv[3:])
    else:
        main(sys.argv[1], sys.argv[2])
