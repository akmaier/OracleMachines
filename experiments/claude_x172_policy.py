"""X172 (policy part): v7k11t = v7k11 with the mod-q transcript route in front, certificates checked by verifier v7.

Gates (structural, computed once):
  parity    >= 10 clause groups (same variable set) that are complete parity constraints (AA9.parity_of_group), covering
            >= 90 % of the clauses
  onehot q  >= 10 one-hot sets of size q (at-least-one clause + all pairwise exclusions), q = 3 or 5 (X147.onehots)
  pairs     >= 10 binary clauses on pairwise disjoint variables, >= 90 % of the other clauses on variables of those pairs
            (X155's compact mod 3)
  triples   >= 10 X161 triples (three forbid clauses of width 3 on one variable set)
The first passing gate's emitter (X172's emit_*) runs in a 6 s CPU slice; its certificate (oracle-cert-7,
transcript_modq) is verified by verify_certificate_v7; on decline, slice expiry or rejection, v7k11 runs unchanged on the
same 10 s clock.
Inputs: fresh Tseitin instances with each experiment's generator and new seeds ('x172p:<fam>:<n>:<s>:<kind>'), sizes at
and above where CDCL timed out in the experiments; and every W6 source that passes a gate (W6 sources failing all gates
run v7k11 byte-identically, apart from the gate's CPU).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x172_policy gates W6DIR            (gate hits and gate CPU on W6)
  python3 -m experiments.claude_x172_policy run WORK W6DIR         (paired v7k11t vs v7k11)
  python3 -m experiments.claude_x172_policy one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X172.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x172-transcript-kind')


def which_gate(cnf):
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_x147_mod5_transcript as X147
    import experiments.claude_x161_compact_mod5 as X161
    m = len(cnf)
    by = defaultdict(list)
    for c in cnf:
        by[frozenset(abs(l) for l in c)].append(c)
    par = [g for vs, g in by.items() if len(vs) >= 2 and len(g) == 2 ** (len(vs) - 1) and AA9.parity_of_group(g)]
    if len(par) >= 10 and sum(len(g) for g in par) >= 0.9 * m:
        return 'parity'
    cset = {frozenset(c) for c in cnf}
    for q in (3, 5):
        n_oh = sum(1 for c in cnf if len(c) == q and len({abs(l) for l in c}) == q
                   and all(frozenset((-a, -b)) in cset for a, b in combinations(c, 2)))
        if n_oh >= 10:
            return f'onehot{q}'
    bins = [c for c in cnf if len(c) == 2]
    bv = [abs(l) for c in bins for l in c]
    if len(bins) >= 10 and len(set(bv)) == len(bv):
        bvs = set(bv)
        rest = [c for c in cnf if len(c) != 2]
        if rest and sum(all(abs(l) in bvs for l in c) for c in rest) >= 0.9 * len(rest):
            return 'pairs'
    if len(X161.triples(cnf)) >= 10:
        return 'triples'
    return None


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x172_transcript_kind as K
    import verify_certificate_v7 as V7
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    g = which_gate(cnf)
    say(attempt='transcript_gate', result=g or 'none', route_cpu=round(time.process_time() - t0, 3))
    if g:
        emit = {'parity': K.emit_aa9, 'onehot3': K.emit_x144, 'onehot5': lambda c: K.emit_x147(c, 5),
                'pairs': K.emit_x155, 'triples': K.emit_x161}[g]
        try:
            e = V93.run_slice(lambda: emit(cnf), 6.0)
        except (V93.Slice, TimeoutError):
            e = None
        except Exception as ex:
            say(error=repr(ex)[:200])
            e = None
        if e:
            cert, _ = e
            out = Path(outdir)
            (out / f'{name}.cnf').write_bytes(raw)
            p = out / f'{name}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-7', kind='transcript_modq', cnf_sha256=h, **cert)))
            ok, why = V7.verify(p)
            wrong = truth == 'True'
            r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
            say(attempt='transcript', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route=f'transcript_{g}', answer=False, sha256=h)
                return
        else:
            say(attempt='transcript', result='declined', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x175_v7k11 as X175
    X175.worker(cnf_path, truth, outdir, name)


def fresh(work):
    import experiments.claude_aa9_row_transcript as AA9
    import experiments.claude_x144_mod3_transcript as X144
    import experiments.claude_x147_mod5_transcript as X147
    import experiments.claude_x155_compact_mod3 as X155
    import experiments.claude_x161_compact_mod5 as X161
    import experiments.claude_x172_transcript_kind as K
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    gens = [('aa9', (100, 400), lambda n, sd, k: AA9.instance(n, sd, k)),
            ('x144', (40, 100), lambda n, sd, k: X144.instance(n, sd, k)),
            ('x147', (20, 40), lambda n, sd, k: X147.instance(n, 5, sd, k)),
            ('x155', (40, 60), lambda n, sd, k: X155.instance(n, sd, k)),
            ('x161', (20, 30), lambda n, sd, k: X161.instance(n, sd, k))]
    items = []
    for fam, ns, gen in gens:
        for n in ns:
            for s in range(2):
                for kind in ('verbatim', 'rowequiv'):
                    cnf, truth = gen(n, f'x172p:{fam}:{n}:{s}:{kind}', kind)
                    raw = K.dimacs([tuple(c) for c in cnf])
                    sid = f'{fam}_{n}_{s}_{kind}'
                    (d / f'{sid}.cnf').write_bytes(raw)
                    items.append(dict(id=sid, truth=truth, sha256=hashlib.sha256(raw).hexdigest(), path=str(d / f'{sid}.cnf')))
    return items


def gates(w6):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    hits, cpu, mx = [], 0.0, 0.0
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        t = time.process_time()
        g = which_gate(cnf)
        dt = time.process_time() - t
        cpu += dt
        mx = max(mx, dt)
        if g:
            hits.append(dict(id=s['id'], name=s['aliases'][0]['name'], gate=g, truth=s.get('truth')))
    r = dict(hits=hits, n_hits=len(hits), by_gate=Counter(h['gate'] for h in hits), gate_cpu_total=round(cpu, 1), gate_cpu_max=round(mx, 3))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'w6_gates.json').write_text(json.dumps(r, indent=1))
    print(json.dumps({k: v for k, v in r.items() if k != 'hits'}, indent=1))
    return hits


def run(work, w6):
    import experiments.claude_x125_policy_v7i as V7J
    items = fresh(work)
    hits = json.loads((OUT / 'w6_gates.json').read_text())['hits']
    items += [dict(id=f"w6_{h['id']}", name=h['name'], truth=h['truth'], path=str(Path(w6) / 'src' / f"{h['id']}.cnf")) for h in hits]
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def pair(t_):
        i, it = t_
        res = {}
        for a in (('v7k11t', 'v7k11') if i % 2 == 0 else ('v7k11', 'v7k11t')):
            mod = 'experiments.claude_x172_policy' if a == 'v7k11t' else 'experiments.claude_x175_v7k11'
            res[a] = V7J.call_full(mod, Path(it['path']), str(it['truth']), certs, f"{it['id']}__{a}")
        return dict(it, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            print(json.dumps(dict(id=r['id'], truth=r['truth'], v7k11t=(r['v7k11t']['result'], r['v7k11t']['route'], r['v7k11t']['cpu']),
                                  v7k11=(r['v7k11']['result'], r['v7k11']['route'], r['v7k11']['cpu']))), flush=True)
    (OUT / 'policy.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    fr = [r for r in rows if not r['id'].startswith('w6_')]
    w = [r for r in rows if r['id'].startswith('w6_')]
    s = dict(fresh=dict(n=len(fr), unsat=sum(r['truth'] is False for r in fr), v7k11t=sum(ok(r, 'v7k11t') for r in fr), v7k11=sum(ok(r, 'v7k11') for r in fr),
                        by_family={f: dict(v7k11t=sum(ok(r, 'v7k11t') for r in fr if r['id'].startswith(f)), v7k11=sum(ok(r, 'v7k11') for r in fr if r['id'].startswith(f)),
                                           n=sum(r['id'].startswith(f) for r in fr)) for f in ('aa9', 'x144', 'x147', 'x155', 'x161')},
                        v7k11t_only=[r['id'] for r in fr if ok(r, 'v7k11t') and not ok(r, 'v7k11')], v7k11_only=[r['id'] for r in fr if ok(r, 'v7k11') and not ok(r, 'v7k11t')],
                        transcript_cpu=sorted(r['v7k11t']['cpu'] for r in fr if (r['v7k11t']['route'] or '').startswith('transcript'))),
             w6_gated=dict(n=len(w), v7k11t=sum(ok(r, 'v7k11t') for r in w), v7k11=sum(ok(r, 'v7k11') for r in w),
                           v7k11t_only=[r['name'] for r in w if ok(r, 'v7k11t') and not ok(r, 'v7k11')], v7k11_only=[r['name'] for r in w if ok(r, 'v7k11') and not ok(r, 'v7k11t')]),
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('v7k11t', 'v7k11')),
             rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in rows for a in ('v7k11t', 'v7k11')))
    (OUT / 'policy.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'gates':
        gates(sys.argv[2])
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:4])
    else:
        worker(*sys.argv[2:6])
