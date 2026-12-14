"""X192: the ordering route within the clock at n >= 60: an 'ordering' certificate kind (verifier v8) instead of RUP.

X185: v7k6o's ordering route (V95 detection, O(n^2)-line RUP proof, verifier v6) certifies n = 60 in 9.1-9.5 s and
nothing above; X188's ordering_60_plain timed out. Stage profile (renamed V43 orderings; this module's `profile`):
parse 0.08 / 0.29 / 0.70 s, detection <= 0.05 s, proof emission <= 0.02 s, but v6's RUP check 1.5 / 8.3 / 27.1 s at
n = 40 / 60 / 80: every lemma B_{m-1}(i) is propagated over the n^3 transitivity clauses.
New: verifier/verify_certificate_v8.py, kind 'ordering' (format oracle-cert-8): the certificate is the matrix of
literals lit[j][i] playing x(j, i); the verifier checks that the source contains the image of every antisymmetry,
transitivity (pairwise distinct triples) and predecessor clause; the ordering principle without totality is
unsatisfiable for every n >= 2 (V95's resolution derivation, restated in v8's docstring), so the source is UNSAT.
No proof lines; n^3 clause lookups.
v7k6o8 = X185's v7k6o with the ordering route emitting the v8 certificate (same detection, same fallback to v7k6).
Measured:
  accept     V43 orderings n = 10, 20, ..., 100 (and 120), plain, V88-renamed and X75-transformed: v8 accepts
  tampers    per accepted certificate of n = 10 / 20 / 40: one antisymmetry, transitivity or predecessor clause removed
             from the source (certificate unchanged); two off-diagonal entries swapped; one entry negated; a diagonal
             entry set; n changed; a forged certificate for X185's SAT controls (one predecessor clause dropped:
             detection's lit from the full formula, applied to the SAT formula); every one must be rejected
  clock      v7k6o8 vs v7k6o (X185), one cold process each, 10 s CPU, on renamed and X75-transformed orderings n = 40,
             50, ..., 100, 120 (seeds 'x192:<n>:<form>'), artifacts re-verified in a separate process by v8
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x192_ordering_kind run WORK
  python3 -m experiments.claude_x192_ordering_kind one CNF TRUTH OUTDIR NAME   (v7k6o8 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X192.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x192-ordering-kind')


def cert_for(n, lit, raw):
    M = [[0 if i == j else lit[(j, i)] for i in range(n)] for j in range(n)]
    return dict(format='oracle-cert-8', kind='ordering', n=n, lit=M, cnf_sha256=hashlib.sha256(raw).hexdigest())


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v95_ordering_proofs as V95
    import verify_certificate_v8 as V8
    import verify_model as VM
    t0 = time.process_time()
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    d = V95.detect(cnf)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    say(attempt='ordering_detect', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(cert_for(d[0], d[1], raw)))
        ok, why = V8.verify(p)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='ordering8', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='ordering8', answer=False, sha256=h)
            return
        p.unlink()
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def forms(n, seed):
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_x75_class_invariance as X75
    raw = [tuple(c) for c in V43.ordering(n)]
    return raw, {'plain': raw, 'renamed': V88.rename(raw, f'{seed}:r'), 'transformed': X75.transform(raw, f'{seed}:t')}


def check(d, name, cnf, cert):
    import experiments.claude_x172_transcript_kind as K
    sys.path.insert(0, 'verifier')
    import verify_certificate_v8 as V8
    raw = K.dimacs([tuple(c) for c in cnf])
    cert = dict(cert, cnf_sha256=hashlib.sha256(raw).hexdigest())
    (d / f'{name}.cnf').write_bytes(raw)
    (d / f'{name}.cert.json').write_text(json.dumps(cert))
    t = time.process_time()
    ok, why = V8.verify(d / f'{name}.cert.json')
    return ok, why, round(time.process_time() - t, 3)


def accept_and_tamper(d):
    import experiments.claude_v95_ordering_proofs as V95
    acc, tam = [], []
    for n in list(range(10, 101, 10)) + [120]:
        raw, fs = forms(n, f'x192:acc:{n}')
        for form, cnf in fs.items():
            det = V95.detect([tuple(c) for c in cnf])
            if det is None:
                acc.append(dict(n=n, form=form, detected=False))
                continue
            ok, why, cpu = check(d, 'acc', cnf, cert_for(det[0], det[1], b''))
            acc.append(dict(n=n, form=form, detected=True, accepted=ok, reason=why, verify_cpu=cpu))
            if n not in (10, 20, 40):
                continue
            base = cert_for(det[0], det[1], b'')
            M = base['lit']
            rng = random.Random(f'x192:tamper:{n}:{form}')
            lit = det[1]
            nn = det[0]
            norm = lambda c: tuple(sorted(set(c)))
            cs = [tuple(c) for c in cnf]
            i0, j0, k0 = rng.sample(range(nn), 3)
            trans = norm((-lit[(i0, j0)], -lit[(j0, k0)], lit[(i0, k0)]))
            pred = norm(tuple(lit[(j, 0)] for j in range(nn) if j != 0))
            a0, b0 = rng.sample(range(nn), 2)
            anti_c = norm((-lit[(a0, b0)], -lit[(b0, a0)]))
            cases = {
                'drop_antisymmetry': ([c for c in cs if norm(c) != anti_c], base),
                'drop_transitivity': ([c for c in cs if norm(c) != trans], base),
                'drop_predecessor': ([c for c in cs if norm(c) != pred], base),
            }
            M2 = [r[:] for r in M]
            (p1, q1), (p2, q2) = rng.sample([(a, b) for a in range(nn) for b in range(nn) if a != b], 2)
            M2[p1][q1], M2[p2][q2] = M2[p2][q2], M2[p1][q1]
            cases['swap_entries'] = (cs, dict(base, lit=M2))
            M3 = [r[:] for r in M]
            M3[a0][b0] = -M3[a0][b0]
            cases['negate_entry'] = (cs, dict(base, lit=M3))
            M4 = [r[:] for r in M]
            M4[0][0] = M[0][1]
            cases['diagonal_set'] = (cs, dict(base, lit=M4))
            cases['n_minus_1'] = (cs, dict(base, n=nn - 1, lit=[r[:nn - 1] for r in M[:nn - 1]]))
            cases['n_plus_1'] = (cs, dict(base, n=nn + 1, lit=[r + [M[0][1]] for r in M] + [[M[0][1]] * nn + [0]]))
            for t, (cnf_t, cert_t) in cases.items():
                ok, why, cpu = check(d, 'tam', cnf_t, cert_t)
                tam.append(dict(n=n, form=form, tamper=t, rejected=not ok, reason=why))
    # forged certificates for SAT controls (one predecessor clause dropped; X185's drop_pred)
    for n in (10, 20, 30, 40):
        raw, fs = forms(n, f'x192:sat:{n}')
        det = V95.detect(raw)
        sat = raw[:-n] + raw[-n + 1:]
        ok, why, cpu = check(d, 'sat', sat, cert_for(det[0], det[1], b''))
        tam.append(dict(n=n, form='plain', tamper='forged_sat_drop_pred', rejected=not ok, reason=why))
    return acc, tam


def clock(work):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x172_transcript_kind as K
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    items = []
    for n in list(range(40, 101, 10)) + [120]:
        raw, fs = forms(n, f'x192:{n}')
        for form in ('renamed', 'transformed'):
            p = work / 'src' / f'ordering_{n}_{form}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in fs[form]]))
            items.append(dict(id=p.stem, n=n, form=form, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    arms = {'v7k6o8': 'experiments.claude_x192_ordering_kind', 'v7k6o': 'experiments.claude_x185_ordering_route'}

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7k6o8', 'v7k6o') if i % 2 == 0 else ('v7k6o', 'v7k6o8')):
            r = V7J.call_full(arms[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                c = certs / f"{it['id']}__{a}.cert.json"
                pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v8.py', str(c)], capture_output=True, text=True)
                r['replay'] = 'ok' if pr.returncode == 0 else pr.stdout.strip()[:80]
            r['route_cpu'] = {x[0]: x[2] for x in r.pop('attempts')}
            row[a] = r
        return row
    rows = []
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            print(json.dumps(dict(id=r['id'], **{a: (r[a]['result'], r[a]['route'], r[a]['cpu'], r[a].get('replay')) for a in arms})), flush=True)
    return rows


def run(work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'checks'
    d.mkdir(parents=True, exist_ok=True)
    acc, tam = accept_and_tamper(d)
    (OUT / 'accept.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in acc))
    (OUT / 'tamper.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in tam))
    print(json.dumps(dict(accepted=sum(r.get('accepted', False) for r in acc), n=len(acc), tampers=len(tam), rejected=sum(r['rejected'] for r in tam))), flush=True)
    rows = clock(work)
    (OUT / 'clock.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(accept=dict(n=len(acc), detected=sum(r['detected'] for r in acc), accepted=sum(r.get('accepted', False) for r in acc),
                         verify_cpu_by_n={n: max(r['verify_cpu'] for r in acc if r['n'] == n and r.get('detected')) for n in sorted({r['n'] for r in acc})}),
             tamper=dict(n=len(tam), rejected=sum(r['rejected'] for r in tam), accepted_tampers=[r for r in tam if not r['rejected']],
                         by_kind={t: sum(r['rejected'] for r in tam if r['tamper'] == t) for t in sorted({r['tamper'] for r in tam})}),
             clock=dict(n=len(rows), v7k6o8=sum(ok(r, 'v7k6o8') for r in rows), v7k6o=sum(ok(r, 'v7k6o') for r in rows),
                        largest_n={a: max([r['n'] for r in rows if ok(r, a)] or [None]) for a in ('v7k6o8', 'v7k6o')},
                        cpu={r['id']: (r['v7k6o8']['cpu'], r['v7k6o']['cpu']) for r in rows},
                        replay_failures=[(r['id'], a) for r in rows for a in ('v7k6o8', 'v7k6o') if ok(r, a) and r[a].get('replay') != 'ok']))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
