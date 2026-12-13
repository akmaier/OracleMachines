"""X109: local search as a SAT witness route for the random / planted complement (SAT witness, after Y4).

Y4: 16 of v7's 25 W6 SAT misses are random or planted 3-SAT (sat_*, random_sat_*, exact4_sat_*) that no recognizer
touches and CDCL misses in 10 s. Here a frozen probSAT (Balint and Schoening 2012; break-only polynomial rule,
p(flip x) proportional to (eps + break(x))^(-cb) with cb = 2.3 and eps = 1.0, chosen in a uniformly random unsatisfied
clause; seeded 'x109:<id>'; no restarts) runs in one cold process with RLIMIT_CPU = 10 s; a found assignment is
written as oracle-model-1 and checked by verify_model.py on the source bytes. V89 CDCL runs on the same bytes in the
same clock (comparator). Inputs: every W6 source whose name starts with sat_, random, rand or exact4 (both verdicts;
the UNSAT ones are the negative control: local search can never answer them).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x109_local_search W6DIR WORKDIR
  python3 -m experiments.claude_x109_local_search one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X109.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/x109-local-search')
CB, EPS = 2.3, 1.0


def probsat(cnf, rng, say=None):
    nv = max(abs(l) for c in cnf for l in c)
    val = [False] + [rng.random() < 0.5 for _ in range(nv)]
    occ = [[] for _ in range(2 * nv + 2)]                 # literal index: v * 2 + (l < 0)
    idx = lambda l: 2 * abs(l) + (l < 0)
    for ci, c in enumerate(cnf):
        for l in c:
            occ[idx(l)].append(ci)
    ntrue = [0] * len(cnf)
    crit = [0] * len(cnf)                                # the true literal's variable when ntrue == 1
    brk = [0] * (nv + 1)
    unsat, pos = [], [-1] * len(cnf)
    for ci, c in enumerate(cnf):
        t = [l for l in c if val[abs(l)] == (l > 0)]
        ntrue[ci] = len(t)
        if len(t) == 0:
            pos[ci] = len(unsat)
            unsat.append(ci)
        elif len(t) == 1:
            crit[ci] = abs(t[0])
            brk[abs(t[0])] += 1
    table = [(EPS + b) ** -CB for b in range(64)]
    flips = 0
    while unsat:
        ci = unsat[rng.randrange(len(unsat))]
        c = cnf[ci]
        ws = [table[brk[abs(l)]] if brk[abs(l)] < 64 else 0.0 for l in c]
        r = rng.random() * sum(ws)
        k = 0
        while k < len(c) - 1 and r >= ws[k]:
            r -= ws[k]
            k += 1
        v = abs(c[k])
        flips += 1
        val[v] = not val[v]
        now_true, now_false = (2 * v) if val[v] else (2 * v + 1), (2 * v + 1) if val[v] else (2 * v)
        for cj in occ[now_true]:                         # clauses gaining a true literal
            ntrue[cj] += 1
            if ntrue[cj] == 1:
                j = pos[cj]
                last = unsat.pop()
                if last != cj:
                    unsat[j] = last
                    pos[last] = j
                pos[cj] = -1
                crit[cj] = v
                brk[v] += 1
            elif ntrue[cj] == 2:
                brk[crit[cj]] -= 1
        for cj in occ[now_false]:                        # clauses losing a true literal
            ntrue[cj] -= 1
            if ntrue[cj] == 0:
                pos[cj] = len(unsat)
                unsat.append(cj)
                brk[v] -= 1
            elif ntrue[cj] == 1:
                w = next(abs(l) for l in cnf[cj] if val[abs(l)] == (l > 0))
                crit[cj] = w
                brk[w] += 1
        if say and flips % 200000 == 0:
            say(step='progress', flips=flips, unsat=len(unsat))
    return {v: val[v] for v in range(1, nv + 1)}, flips


def worker(arm, cnf_path, outdir):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    name = Path(cnf_path).stem + f'__{arm}'
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw)
    if arm == 'probsat':
        model, flips = probsat(cnf, random.Random(f'x109:{Path(cnf_path).stem}'), say)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
        ok, why = VM.verify(p)
        say(final='model' if ok else 'rejected', flips=flips, reason=why)
        return
    st, res = V89.cdcl(cnf, Counter())
    if st == 'SAT':
        p = out / f'{name}.model.json'
        nv = max(abs(l) for c in cnf for l in c)
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if res.get(v)))))
        ok, why = VM.verify(p)
        say(final='model' if ok else 'rejected', reason=why)
    else:
        (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in res))
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
        ok, why = VC.verify(p)
        say(final='refutation' if ok else 'rejected', reason=why)


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x109_local_search', 'one', arm, str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    prog = [e for e in ev if e.get('step') == 'progress']
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), cpu=fin['cpu'] if fin else 10.0,
                flips=(fin or {}).get('flips') or (prog[-1]['flips'] if prog else None), last_unsat=prog[-1]['unsat'] if prog and not fin else None)


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    srcs = [s for s in json.loads((Path(w6) / 'sources.json').read_text())
            if (s.get('aliases') or [{}])[0].get('name', '').startswith(('sat_', 'random', 'rand', 'exact4'))]
    v7 = {json.loads(l)['id']: json.loads(l)['x105'] for l in open('experiments/results/x105-policy-v7/run.jsonl') if json.loads(l)['panel'] == 'w6'}

    def one(s):
        p = Path(w6) / 'src' / f"{s['id']}.cnf"
        return dict(id=s['id'], name=s['aliases'][0]['name'], truth=s.get('truth'), sha256=s['sha256'],
                    probsat=call('probsat', p, work), cdcl=call('cdcl', p, work), v7=dict(result=v7[s['id']]['result'], route=v7[s['id']]['route']))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, srcs):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(name=r['name'], truth=r['truth'], ps=(r['probsat']['result'], r['probsat']['cpu'], r['probsat']['flips']),
                                  cdcl=(r['cdcl']['result'], r['cdcl']['cpu']), v7=r['v7']['result'])), flush=True)
    sat = [r for r in rows if r['truth'] is True]
    uns = [r for r in rows if r['truth'] is False]
    fam = lambda n: n.split('_')[0] + ('_sat' if '_sat' in n else '')
    s = dict(sat=len(sat), probsat_models=sum(r['probsat']['result'] == 'model' for r in sat), cdcl_models=sum(r['cdcl']['result'] == 'model' for r in sat),
             v7_certified_sat=sum(r['v7']['result'] == 'certified' for r in sat),
             probsat_only=[r['name'] for r in sat if r['probsat']['result'] == 'model' and r['cdcl']['result'] != 'model'],
             v7_misses_answered_by_probsat=[r['name'] for r in sat if r['v7']['result'] != 'certified' and r['probsat']['result'] == 'model'],
             unsat=len(uns), probsat_models_on_unsat=sum(r['probsat']['result'] == 'model' for r in uns),
             rejected=sum(r[a]['result'] == 'rejected' for r in rows for a in ('probsat', 'cdcl')),
             by_family={f: dict(n=sum(fam(r['name']) == f for r in sat), probsat=sum(fam(r['name']) == f and r['probsat']['result'] == 'model' for r in sat),
                                cdcl=sum(fam(r['name']) == f and r['cdcl']['result'] == 'model' for r in sat)) for f in sorted({fam(r['name']) for r in sat})})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
