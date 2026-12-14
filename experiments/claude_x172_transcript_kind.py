"""X172: the mod-q transcripts of AA9 / X144 / X147 / X155 / X161 as certificates of a verifier kind (verifier v7).

The transcripts were checked by each experiment's own checker. verifier/verify_certificate_v7.py (new; v1 - v6 unchanged)
adds kind 'transcript_modq' (format oracle-cert-7): cells (one-hot literal groups, or bit patterns of <= 4 variables
whose other assignments are excluded by source clauses), groups of cited source clauses that must exclude every value
tuple violating the claimed equation, and multipliers whose weighted sum is 0 = nonzero mod q. Emitters here translate
each experiment's recovered transcript:
  AA9 (q = 2)   each variable is a bits cell with patterns (-v), (v); each cited parity group an equation with all
                coefficients 1 (the constant is the one under which the cited clauses exclude every violating tuple)
  X144 (q = 3)  one-hot triples, value = position in the recovered label; equation_of gives coefficients / constant
  X147 (q = 3, 5) one-hot sets with the global labelling; coefficients / constant from the transcript
  X155 (q = 3)  bits cells: the three allowed patterns of each pair; coefficients / constant by X155.fit
  X161 (q = 5)  bits cells: the five patterns of each triple; coefficients / constant from the transcript
Each certificate is written next to its CNF and checked by v7 (and the experiment's own checker); then a tamper suite:
multiplier, coefficient, constant changed; a cited clause dropped or replaced by a non-source clause; two patterns of a
cited cell swapped; a group removed. Every tampered certificate must be rejected.
Inputs: each experiment's own grid and seeds (instance() unchanged), so the CNFs are byte-identical to theirs.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x172_transcript_kind WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task X172.
"""
from collections import Counter, defaultdict
import copy
import hashlib
from itertools import product
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v7 as V7   # noqa: E402

OUT = Path('experiments/results/x172-transcript-kind')


def dimacs(cnf):
    nv = max(abs(l) for c in cnf for l in c)
    return (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def group_const(q, cells, idx, coefs, clauses):
    """The constant under which the clauses exclude every violating tuple, or None."""
    cs = [tuple(x) for x in clauses]
    for c in range(q):
        ok = True
        for vals in product(range(q), repeat=len(idx)):
            if sum(a * v for a, v in zip(coefs, vals)) % q == c:
                continue
            A = {}
            for i, v in zip(idx, vals):
                p = cells[i]['patterns'][v]
                if cells[i]['kind'] == 'onehot':
                    A.update({abs(m[0]): (m[0] == p[0]) == (m[0] > 0) for m in cells[i]['patterns']})
                else:
                    A.update({abs(l): l > 0 for l in p})
            if not any(all(abs(l) in A and A[abs(l)] != (l > 0) for l in x) for x in cs):
                ok = False
                break
        if ok:
            return c
    return None


def emit_aa9(cnf):
    import experiments.claude_aa9_row_transcript as AA9
    eqs, tr = AA9.recover(cnf)
    if tr is None:
        return None
    vs = sorted({v for k in tr for v in eqs[k][0]})
    cid = {v: i for i, v in enumerate(vs)}
    cells = [dict(kind='bits', patterns=[[-v], [v]]) for v in vs]
    groups = []
    for k in tr:
        idx = [cid[v] for v in sorted(eqs[k][0])]
        clauses = [list(cnf[i]) for i in eqs[k][2]]
        c = group_const(2, cells, idx, [1] * len(idx), clauses)
        groups.append(dict(cells=idx, coefs=[1] * len(idx), const=c, mult=1, clauses=clauses))
    return dict(q=2, cells=cells, groups=groups), (lambda: AA9.check(cnf, [[cnf[i] for i in eqs[k][2]] for k in tr]))


def emit_x144(cnf):
    import experiments.claude_x144_mod3_transcript as X144
    eqs, tr = X144.recover(cnf)
    if tr is None:
        return None
    trips = {i: tuple(t) for i, t in tr['labels'].items()}
    order = sorted(trips)
    cid = {trips[i]: k for k, i in enumerate(order)}
    cells = [dict(kind='onehot', patterns=[[l] for l in trips[i]]) for i in order]
    trip_of = {l: t for t in trips.values() for l in t}
    label = {t: list(t) for t in trips.values()}
    groups = []
    for clauses, m in tr['groups']:
        row, c = X144.equation_of(clauses, trip_of, label)
        ts = sorted(row, key=lambda t: cid[t])
        groups.append(dict(cells=[cid[t] for t in ts], coefs=[row[t] for t in ts], const=c, mult=m, clauses=[list(x) for x in clauses]))
    return dict(q=3, cells=cells, groups=groups), (lambda: X144.check(cnf, tr))


def emit_x147(cnf, q):
    import experiments.claude_x147_mod5_transcript as X147
    R, eqs, tr = X147.recover(cnf, q)
    if tr is None:
        return None
    order = sorted(tr['labels'])
    cid = {i: k for k, i in enumerate(order)}
    cells = [dict(kind='onehot', patterns=[[l] for l in tr['labels'][i]]) for i in order]
    groups = []
    for g in tr['groups']:
        ids = sorted(g['coefs'])
        groups.append(dict(cells=[cid[i] for i in ids], coefs=[g['coefs'][i] for i in ids], const=g['const'], mult=g['mult'], clauses=g['clauses']))
    return dict(q=q, cells=cells, groups=groups), (lambda: X147.check(cnf, tr))


def emit_x155(cnf):
    import experiments.claude_x155_compact_mod3 as X155
    eqs, tr = X155.recover(cnf)
    if tr is None:
        return None
    pairs = {i: (tuple(e['forbid']), [tuple(x) for x in e['labels']]) for i, e in tr['pairs'].items()}
    order = sorted(pairs)
    cid = {pairs[i][0]: k for k, i in enumerate(order)}
    cells = [dict(kind='bits', patterns=[list(p) for p in pairs[i][1]]) for i in order]
    label = {f: labs for f, labs in pairs.values()}
    by_var = {abs(l): f for f in label for l in f}
    groups = []
    for g in tr['groups']:
        cl = [tuple(c) for c in g['clauses']]
        ps = {by_var[abs(l)] for c in cl for l in c}
        row, c = X155.fit(cl, ps, label)
        fs = sorted(row, key=lambda f: cid[f])
        groups.append(dict(cells=[cid[f] for f in fs], coefs=[row[f] for f in fs], const=c, mult=g['mult'], clauses=[list(x) for x in cl]))
    return dict(q=3, cells=cells, groups=groups), (lambda: X155.check(cnf, tr))


def emit_x161(cnf):
    import experiments.claude_x161_compact_mod5 as X161
    R, eqs, tr = X161.recover(cnf)
    if tr is None:
        return None
    order = sorted(tr['labels'])
    cid = {i: k for k, i in enumerate(order)}
    cells = [dict(kind='bits', patterns=[list(p) for p in tr['labels'][i]]) for i in order]
    groups = []
    for g in tr['groups']:
        ids = sorted(g['coefs'])
        groups.append(dict(cells=[cid[i] for i in ids], coefs=[g['coefs'][i] for i in ids], const=g['const'], mult=g['mult'], clauses=g['clauses']))
    return dict(q=5, cells=cells, groups=groups), (lambda: X161.check(cnf, tr))


def inputs():
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_x144_mod3_transcript as X144
    import experiments.claude_x147_mod5_transcript as X147
    import experiments.claude_x155_compact_mod3 as X155
    import experiments.claude_x161_compact_mod5 as X161
    kinds = ('verbatim', 'rowequiv', 'flipped')
    for n in (20, 50, 100, 200, 400):
        for s in range(3):
            for k in kinds:
                yield 'aa9', f'aa9_{n}_{s}_{k}', lambda n=n, s=s, k=k: AA9.instance(n, f'aa9:{n}:{s}', k), emit_aa9
    for n in (10, 20, 40, 70, 100):
        for s in range(3):
            for k in kinds:
                yield 'x144', f'x144_{n}_{s}_{k}', lambda n=n, s=s, k=k: X144.instance(n, f'x144:{n}:{s}:{k}', k), emit_x144
    for q, ns in ((3, (10, 20)), (5, (10, 20, 40))):
        for n in ns:
            for s in range(3):
                for k in kinds:
                    yield 'x147', f'x147_{q}_{n}_{s}_{k}', lambda n=n, s=s, k=k, q=q: X147.instance(n, q, f'x147:{q}:{n}:{s}:{k}', k), (lambda cnf, q=q: emit_x147(cnf, q))
    for n in (10, 20, 40, 60):
        for s in range(3):
            for k in kinds:
                yield 'x155', f'x155_{n}_{s}_{k}', lambda n=n, s=s, k=k: X155.instance(n, f'x155:{n}:{s}:{k}', k), emit_x155
    for n in (10, 20, 30):
        for s in range(3):
            for k in kinds:
                yield 'x161', f'x161_{n}_{s}_{k}', lambda n=n, s=s, k=k: X161.instance(n, f'x161:{n}:{s}:{k}', k), emit_x161


def tampers(cert, cnf):
    q = cert['q']
    cset = {tuple(sorted(set(c))) for c in cnf}
    g0 = cert['groups'][0]
    out = []
    t = copy.deepcopy(cert); t['groups'][0]['mult'] = (g0['mult'] + 1) % q; out.append(('mult', t))      # a different residue (0 = group dropped)
    t = copy.deepcopy(cert); t['groups'][0]['coefs'][0] = (g0['coefs'][0] + 1) % q; out.append(('coef', t))
    t = copy.deepcopy(cert); t['groups'][0]['const'] = (g0['const'] + 1) % q; out.append(('const', t))
    t = copy.deepcopy(cert); t['groups'][0]['clauses'] = g0['clauses'][1:]; out.append(('drop_clause', t))
    t = copy.deepcopy(cert)
    cl = list(g0['clauses'][0])
    for i in range(len(cl)):
        cl2 = cl[:i] + [-cl[i]] + cl[i + 1:]
        if tuple(sorted(set(cl2))) not in cset:
            t['groups'][0]['clauses'][0] = cl2
            break
    out.append(('foreign_clause', t))
    t = copy.deepcopy(cert)
    c0 = g0['cells'][0]
    p = t['cells'][c0]['patterns']
    p[0], p[1] = p[1], p[0]
    out.append(('swap_patterns', t))
    if len(cert['groups']) > 1:
        t = copy.deepcopy(cert); t['groups'] = t['groups'][1:]; out.append(('drop_group', t))
    return out


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rows, tam = [], Counter()
    for fam, sid, make, emit in inputs():
        cnf, truth = make()
        cnf = [tuple(c) for c in cnf]
        raw = dimacs(cnf)
        h = hashlib.sha256(raw).hexdigest()
        row = dict(family=fam, id=sid, sha256=h, truth_sat=truth, clauses=len(cnf))
        t0 = time.process_time()
        e = emit(cnf)
        row['emit_cpu'] = round(time.process_time() - t0, 3)
        if e is None:
            row['certificate'] = None
        else:
            cert, own = e
            (work / f'{sid}.cnf').write_bytes(raw)
            p = work / f'{sid}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-7', kind='transcript_modq', cnf_sha256=h, **cert)))
            t1 = time.process_time()
            ok, why = V7.verify(p)
            row.update(certificate=True, v7=ok, v7_reason=why, v7_cpu=round(time.process_time() - t1, 3), own_check=own()[0],
                       groups=len(cert['groups']), cells=len(cert['cells']), bytes=p.stat().st_size)
            if ok:
                tr_ = {}
                for name, t in tampers(cert, cnf):
                    pt = work / f'{sid}__{name}.cert.json'
                    (work / f'{sid}__{name}.cnf').write_bytes(raw)
                    pt.write_text(json.dumps(dict(format='oracle-cert-7', kind='transcript_modq', cnf_sha256=h, **t)))
                    tok, twhy = V7.verify(pt)
                    tr_[name] = 'accepted' if tok else 'rejected'
                    tam[(name, tr_[name])] += 1
                row['tampers'] = tr_
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'sha256'}), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = {}
    for fam in ('aa9', 'x144', 'x147', 'x155', 'x161'):
        rs = [r for r in rows if r['family'] == fam]
        s[fam] = dict(inputs=len(rs), unsat=sum(r['truth_sat'] is False for r in rs), certificates=sum(bool(r.get('certificate')) for r in rs),
                      v7_accepted=sum(bool(r.get('v7')) for r in rs), own_check=sum(bool(r.get('own_check')) for r in rs),
                      wrong=sum(bool(r.get('v7')) and r['truth_sat'] is True for r in rs),
                      max_v7_cpu=max((r.get('v7_cpu', 0) for r in rs), default=0), max_bytes=max((r.get('bytes', 0) for r in rs), default=0))
    s['tampers'] = {f'{a}:{b}': n for (a, b), n in sorted(tam.items())}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
