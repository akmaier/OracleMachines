"""X222: ordering beyond n = 120: verifier v10 (per-line reader, tautologies rejected at lookup) and a single-read route.

X218: v9 certifies orderings up to n = 120; at n = 140 reading 2.7 M clauses with v9's reader takes 7.4 s (this module's
measurement). Restricting the index to the widths the certificate cites would not help: the formula is almost all width-3
transitivity clauses. Measured readers at n = 140: v9 7.36 s; frozenset per line 12.1 s; tuple(sorted(set)) per line
without a tautology test 4.41 s.
v10 (verifier/verify_certificate_v10.py): the per-line reader (fast path when every line holds one clause ending in 0;
otherwise v9's general reader), every clause indexed, and v8's 'ordering' check with an image clause present only if it
is non-tautological and in the index (v8 / v9 index exactly the non-tautological clauses, so the verdicts are the same).
Route v7k12g: one read with v10's reader, fast_detect (V95.detect's logic on one bucketing pass; equal results
checked on orderings n = 20 / 60 in three forms and n = 140; 2.05 -> 0.92 s at n = 140), oracle-cert-10 checked in process by
v10.verify_read on that read; otherwise X201's v7k12. The comparator is X218's v7k12f (v9 route).
Measured: X192's accept / tamper suite with v10 (identical verdicts to v8), plus a tautological-image tamper; standalone
v9 vs v10 verify CPU at n = 120-180; v7k12g vs v7k12f end to end (10 s CPU), certificates re-verified by v10 in a
separate process.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x222_ordering_index run WORK
  python3 -m experiments.claude_x222_ordering_index one CNF TRUTH OUTDIR NAME   (v7k12g worker)
Written by Opus (Claude Opus 5.5) for todo.md task X222.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x222-ordering-index')


def fast_detect(clauses):
    """V95.detect restricted to what it uses: the longest clauses (predecessor candidates, scanned by length from the
    longest down as V95 does) and the binary clauses (antisymmetry partners); one pass to bucket them. Returns what
    V95.detect returns (checked on orderings n = 60-140 in this module's run)."""
    from collections import defaultdict
    by_len = defaultdict(list)
    bins = []
    for c in clauses:
        L = len(c)
        if L == 2:
            bins.append(c)
        if L >= 2:
            by_len[L].append(c)
    lengths = sorted(by_len, reverse=True)
    for L in lengths:
        if L < 2:
            break
        cand = by_len[L]
        n = L + 1
        if len(cand) < n:
            continue
        seen, pred = set(), []
        for c in cand:
            vs = {abs(l) for l in c}
            if not vs & seen:
                pred.append(c)
                seen |= vs
        if len(pred) != n:
            continue
        home = {l: i for i, c in enumerate(pred) for l in c}
        partner = {}
        for c in bins:
            if -c[0] in home and -c[1] in home:
                partner[-c[0]] = -c[1]
                partner[-c[1]] = -c[0]
        lit = {}
        for l, i in home.items():
            pp = partner.get(l)
            if pp is None:
                break
            lit[(home[pp], i)] = l
        else:
            if len(lit) == n * (n - 1):
                return n, lit
    return None


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x192_ordering_kind as X192
    import verify_certificate_v10 as V10
    t0 = time.process_time()
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cset, _ = V10.read_index(raw)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    d = fast_detect(cset)
    say(attempt='ordering_detect10', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        cert = dict(X192.cert_for(d[0], d[1], raw), format='oracle-cert-10')
        p.write_text(json.dumps(cert))
        ok, why = V10.verify_read(raw, cset, cert)          # the route's own read (same reader); the replay re-reads
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='ordering10', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='ordering10', answer=False, sha256=h)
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
    import verify_certificate_v10 as V10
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
        c10 = dict(cert, format='oracle-cert-10', cnf_sha256=hashlib.sha256(raw).hexdigest())
        (dd / f'{name}10.cnf').write_bytes(raw)
        (dd / f'{name}10.cert.json').write_text(json.dumps(c10))
        ok10, why10 = V10.verify(dd / f'{name}10.cert.json')
        verdicts.append((r8[0], ok10))
        return r8
    X192.check = check9
    acc, tam = X192.accept_and_tamper(d)
    X192.check = orig_check
    # extra case: a tautological antisymmetry image (lit[j][i] = -lit[i][j]) must be rejected as by v8
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v95_ordering_proofs as V95_
    raw_t = [tuple(c) for c in V43.ordering(6)]
    n_, lit_ = V95_.detect(raw_t)
    bad = X192.cert_for(n_, lit_, b'')
    bad['lit'][1][0] = -bad['lit'][0][1]
    cnf_t = raw_t + [(bad['lit'][0][1], -bad['lit'][0][1])]
    check9(d, 'taut', cnf_t, bad)
    eq = dict(cases=len(verdicts), identical=sum(a == b for a, b in verdicts), v8_accepted=sum(a for a, _ in verdicts), v10_accepted=sum(b for _, b in verdicts))
    print(json.dumps(eq), flush=True)
    # 2 timing and end to end
    (work / 'src').mkdir(exist_ok=True)
    items = []
    for n in (120, 140, 160, 180):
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
        c.write_text(json.dumps(dict(X192.cert_for(dd[0], dd[1], raw), format='oracle-cert-9')))
        t = time.process_time()
        ok9, _ = V9.verify(c)
        t9 = time.process_time() - t
        c.write_text(json.dumps(dict(X192.cert_for(dd[0], dd[1], raw), format='oracle-cert-10')))
        t = time.process_time()
        ok10, _ = V10.verify(c)
        t10 = time.process_time() - t
        it['verify'] = dict(v9=(ok9, round(t9, 2)), v10=(ok10, round(t10, 2)))
        print(json.dumps(dict(id=it['id'], verify=it['verify'])), flush=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    arms = {'v7k12g': 'experiments.claude_x222_ordering_index', 'v7k12f': 'experiments.claude_x218_fast_parse'}

    def pair(t_):
        i, it = t_
        row = dict(it)
        for a in (('v7k12g', 'v7k12f') if i % 2 == 0 else ('v7k12f', 'v7k12g')):
            r = V7J.call_full(arms[a], Path(it['path']), 'False', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v10.py', str(certs / f"{it['id']}__{a}.cert.json")], capture_output=True, text=True)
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
