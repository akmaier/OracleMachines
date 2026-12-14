"""X218: ordering beyond n = 100: a faster source reader in verifier v9 and in the route.

X192: v8's ordering check takes 11.4 s at n = 120, mostly reading 1.4 M clauses (v1's line-by-line read_dimacs and the
normalize that sorts the whole clause list), and the route reads the source a second time (verify_model.read_dimacs).
v9 (verifier/verify_certificate_v9.py): v8's 'ordering' check on a faster reader (one bytes split, one int() pass,
per-clause normalization into a set, no global sort); format oracle-cert-9; every other format delegated to v8.
On renamed orderings n = 60 / 100 / 120 the reader returns exactly v1's normalized clause set, 1.8-2.2x faster
(0.88 -> 0.50, 4.78 -> 2.54, 9.50 -> 4.40 s).
Route v7k12f: one parse with v9's reader; V95.detect on the clause set (sign- and order-agnostic); the certificate
written as oracle-cert-9 and checked by v9 (in process on the route's read: v9.verify_read; the separate replay re-reads); otherwise X201's v7k12 worker (which reads the source again).
Measured:
  equivalence  X192's accept / tamper suite with v9 in place of v8 (certificates re-labelled oracle-cert-9): every verdict
               identical to v8's
  timing       per n = 100, 120, 140, 160 (renamed and X75-transformed): v8 vs v9 verify CPU; v7k12f vs v7k12 end to end
               (one cold process each, 10 s CPU), certificates re-verified by v9 in a separate process
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x218_fast_parse run WORK
  python3 -m experiments.claude_x218_fast_parse one CNF TRUTH OUTDIR NAME   (v7k12f worker)
Written by Opus (Claude Opus 5.5) for todo.md task X218.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x218-fast-parse')


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x192_ordering_kind as X192
    import verify_certificate_v9 as V9
    t0 = time.process_time()
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cset = V9.read_clause_set(raw)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    d = V95.detect(list(cset))
    say(attempt='ordering_detect9', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        cert = dict(X192.cert_for(d[0], d[1], raw), format='oracle-cert-9')
        p.write_text(json.dumps(cert))
        ok, why = V9.verify_read(raw, cset, cert)          # the route's own read (same reader); the replay re-reads
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='ordering9', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='ordering9', answer=False, sha256=h)
            return
        for q in out.glob(f'{name}.*'):
            q.unlink()
    import experiments.claude_x201_v7k12 as X201
    X201.worker(cnf_path, truth, outdir, name)


def run(work):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x192_ordering_kind as X192
    sys.path.insert(0, 'verifier')
    import verify_certificate_v8 as V8
    import verify_certificate_v9 as V9
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    # 1 equivalence: X192's suite with v9 (oracle-cert-9) in place of v8
    d = work / 'suite'
    d.mkdir(parents=True, exist_ok=True)
    verdicts = []
    orig_check = X192.check

    def check9(dd, name, cnf, cert):
        r8 = orig_check(dd, name, cnf, cert)
        raw = K.dimacs([tuple(c) for c in cnf])
        c9 = dict(cert, format='oracle-cert-9', cnf_sha256=hashlib.sha256(raw).hexdigest())
        (dd / f'{name}9.cnf').write_bytes(raw)
        (dd / f'{name}9.cert.json').write_text(json.dumps(c9))
        ok9, why9 = V9.verify(dd / f'{name}9.cert.json')
        verdicts.append((r8[0], ok9))
        return r8
    X192.check = check9
    acc, tam = X192.accept_and_tamper(d)
    X192.check = orig_check
    eq = dict(cases=len(verdicts), identical=sum(a == b for a, b in verdicts), v8_accepted=sum(a for a, _ in verdicts), v9_accepted=sum(b for _, b in verdicts))
    print(json.dumps(eq), flush=True)
    # 2 timing and end to end
    (work / 'src').mkdir(exist_ok=True)
    items = []
    for n in (100, 120, 140, 160):
        raw_cnf, fs = X192.forms(n, f'x218:{n}')
        for form in ('renamed', 'transformed'):
            p = work / 'src' / f'ordering_{n}_{form}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in fs[form]]))
            items.append(dict(id=p.stem, n=n, form=form, path=str(p)))
    import experiments.claude_v95_ordering_proofs as V95
    for it in items:
        raw = Path(it['path']).read_bytes()
        cs = V9.read_clause_set(raw)
        dd = V95.detect(list(cs))
        c = work / 'src' / f"{it['id']}.cert.json"
        c.write_text(json.dumps(X192.cert_for(dd[0], dd[1], raw)))
        t = time.process_time()
        ok8, _ = V8.verify(c)
        t8 = time.process_time() - t
        c.write_text(json.dumps(dict(X192.cert_for(dd[0], dd[1], raw), format='oracle-cert-9')))
        t = time.process_time()
        ok9, _ = V9.verify(c)
        t9 = time.process_time() - t
        it['verify'] = dict(v8=(ok8, round(t8, 2)), v9=(ok9, round(t9, 2)))
        print(json.dumps(dict(id=it['id'], verify=it['verify'])), flush=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    arms = {'v7k12f': 'experiments.claude_x218_fast_parse', 'v7k12': 'experiments.claude_x201_v7k12'}

    def pair(t_):
        i, it = t_
        row = dict(it)
        for a in (('v7k12f', 'v7k12') if i % 2 == 0 else ('v7k12', 'v7k12f')):
            r = V7J.call_full(arms[a], Path(it['path']), 'False', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v9.py', str(certs / f"{it['id']}__{a}.cert.json")], capture_output=True, text=True)
                r['replay'] = 'ok' if pr.returncode == 0 else pr.stdout.strip()[:80]
            r['stages'] = r.pop('attempts')
            row[a] = r
        return row
    with ThreadPoolExecutor(2) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(equivalence=eq, verify={r['id']: r['verify'] for r in rows},
             end_to_end={r['id']: {a: (r[a]['result'], r[a]['cpu']) for a in arms} for r in rows},
             largest_n={a: max([r['n'] for r in rows if ok(r, a)] or [None]) for a in arms},
             replay_failures=[(r['id'], a) for r in rows for a in arms if ok(r, a) and r[a].get('replay') != 'ok'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
