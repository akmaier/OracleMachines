"""X184: a faster blind adder-chain recovery (X162's probing, cut down), and its time on X162's 90 inputs.

X162's recover_generic finds ripple / CLA / carry-select chains blind but costs up to 33 s at s = 12, t = 64: every
candidate c_j (each neighbour of x_(j-1), both signs) gets 96 random + 2 s + 2 fixed probes on every layer. Here, with
the same matching rule (bit b of x_j = the new variable equal, up to sign, to bit b of x_(j-1) + 1 + c_j on every probe;
copies kept, the first-propagated as representative; DFS over the c <-> -out_0 swap; end clauses pick the last copies):
  candidates   only neighbours of x_(j-1) that stay undetermined when x_(j-1) alone is set (one probe)
  staging      (off by default: on X162's 90 it cost more than it saved) on known-order layers a candidate first gets 6 probes (3 densities x c = 0 / 1); only if every bit still
               has a match does it get the full set (the first layer, order unknown, always gets the full set)
  probes       full set: 96 random on the first layer (bit order unknown), 48 random on later layers (order known; 16 / 32 left coincidences),
               plus 'all ones but one bit' / 'all ones' for both c values on every layer
  order        candidates by occurrence count (c_j occurs only in layer j, x_j bit 0 also in layer j + 1)
  lazy         options are generated one at a time; the DFS takes the first that passes and asks for more only on
               backtracking
Soundness is unchanged: the recovered layers are used only through X150's certificate / model, checked on the input.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x184_fast_recovery x162 [PARAMS_JSON TAG]
  python3 -m experiments.claude_x184_fast_recovery paired FRESHDIR W6DIR   (v7k11c vs v7k11, fresh chains + gated W6)
  python3 -m experiments.claude_x184_fast_recovery one CNF TRUTH OUTDIR NAME   (v7k11c worker)
Written by Opus (Claude Opus 5.5) for todo.md task X184.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_aa5_reachable_table as AA5
import experiments.claude_x154_blind_adder as X154
import experiments.claude_x162_other_adders as X162

OUT = Path('experiments/results/x184-fast-recovery')
DENS = X162.DENS


def recover_fast(cnf, probes_first=96, probes_known=48, stage=0, seed='x184:probe'):
    units = [c[0] for c in cnf if len(c) == 1]
    s = len(units)
    if s == 0:
        return None
    sets = Counter(frozenset(abs(l) for l in c) for c in cnf if len(c) == s)
    end = [c for c in cnf if len(c) == s and sets[frozenset(abs(l) for l in c)] >= 2]
    endset = set(map(tuple, end))
    body = [c for c in cnf if len(c) > 1 and tuple(c) not in endset]
    P = X162.Prop(body)
    nbr = {}
    for c in body:
        for l in c:
            nbr.setdefault(abs(l), set()).update(abs(m) for m in c)
    deg = Counter(abs(l) for c in body for l in c)
    rng = random.Random(seed)
    endsets = {frozenset(abs(l) for l in c) for c in end}

    def probe_specs(order_known, n_random):
        specs = [('r', DENS[k % len(DENS)], rng.randrange(2)) for k in range(n_random)]
        specs += [('f', z, e) for z in list(range(s)) + [None] for e in (0, 1)]
        return specs

    def run_probe(spec, prev, order_known, w, L):
        kind, arg, e = spec
        pick = (lambda i_: rng.random() < arg) if kind == 'r' else (lambda i_, z=arg: i_ != z)
        if order_known:
            v = sum(pick(b) << b for b in range(s))
            A = {abs(p): ((v >> b) & 1 == 1) == (p > 0) for b, p in enumerate(prev)}
            bits = None
        else:
            v = None
            bits = {abs(p): int(pick(i_)) for i_, p in enumerate(prev)}
            A = {abs(p): (bits[abs(p)] == 1) == (p > 0) for p in prev}
        A[w] = (e == 1) == (L > 0)
        val = P.run(A)
        return None if val is None else (v, e, bits, val)

    def match_bits(trials, prev, order_known, used, w):
        new = set.intersection(*[set(t_[3]) for t_ in trials]) - used - {abs(p) for p in prev} - {w}
        order = list(prev) if order_known else []
        rest = [] if order_known else list(prev)
        outs, alts = [], []
        rank = {v_: i_ for i_, v_ in enumerate(trials[0][3])}
        for b in range(s):
            match = []
            for a in ([order[b]] if order_known else rest):
                for o in new - {abs(x) for x in outs}:
                    for so in (1, -1):
                        if all((val[o] == (so > 0)) == ((((v if order_known else sum(bits[abs(q)] << i for i, q in enumerate(order + [a]))) + 1 + e) >> b) & 1 == 1)
                               for v, e, bits, val in trials):
                            match.append((a, so * o))
            if not match or len({a for a, _ in match}) != 1:
                return None
            match.sort(key=lambda m: rank[abs(m[1])])
            a = match[0][0]
            if not order_known:
                order.append(a)
                rest.remove(a)
            outs.append(match[0][1])
            alts.append([ol for _, ol in match])
        return order, outs, alts

    def options(prev, order_known, used):
        if order_known:
            base = P.run({abs(p): rng.random() < 0.5 for p in prev}) or {}
        else:
            base = {}
        # c_j occurs only in layer j's clauses, x_j bit 0 also in layer j + 1's: fewer occurrences first resolves the
        # c <-> -out_0 swap without a wasted next layer
        cands = sorted({w for p in prev for w in nbr.get(abs(p), ())} - used - set(base), key=lambda w: (deg[w], w))
        n_random = probes_known if order_known else probes_first
        for w in cands:
            for sg in (1, -1):
                L = sg * w
                if order_known and stage:                 # quick stage (with the order known only 'no match' can fail)
                    quick = [run_probe(('r', d, e), prev, order_known, w, L) for d in (0.3, 0.7, 0.95) for e in (0, 1)][:stage]
                    if any(q is None for q in quick) or match_bits(quick, prev, order_known, used, w) is None:
                        continue
                trials = []
                for spec in probe_specs(order_known, n_random):
                    tr = run_probe(spec, prev, order_known, w, L)
                    if tr is None:
                        trials = None
                        break
                    trials.append(tr)
                if not trials:
                    continue
                m = match_bits(trials, prev, order_known, used, w)
                if m:
                    yield (L,) + m

    def dfs(j, prev, order_known, used, lit):
        any_opt = False
        for L, order, outs, alts in options(prev, order_known, used):
            any_opt = True
            lit2 = dict(lit)
            if j == 0:
                for b, p in enumerate(order):
                    lit2[('x', 0, b)] = p
            lit2[('c', j + 1)] = L
            for b, ol in enumerate(outs):
                lit2[('x', j + 1, b)] = ol
            lit2[('alts', j + 1)] = alts
            r = dfs(j + 1, outs, True, used | {abs(L)} | {abs(o) for o in outs}, lit2)
            if r:
                return r
        if any_opt or j == 0:
            return None
        if endsets:
            alts = lit.get(('alts', j), [[p] for p in prev])
            for es in endsets:
                ch = [next((a for a in al if abs(a) in es), None) for al in alts]
                if None not in ch and {abs(a) for a in ch} == es:
                    lit = dict(lit)
                    for b, a in enumerate(ch):
                        lit[('x', j, b)] = a
                    return j, lit
            return None
        return j, lit
    sys.setrecursionlimit(max(4000, sys.getrecursionlimit()))
    r = dfs(0, [-u for u in units], False, {abs(u) for u in units}, {})
    if r is None:
        return None
    t, lit = r
    xt = {abs(lit[('x', t, b)]): b for b in range(s)}
    R = set()
    for cl in cnf:
        if len(cl) == s and {abs(l) for l in cl} == set(xt):
            r_ = 0
            for l in cl:
                b = xt[abs(l)]
                if l == -lit[('x', t, b)]:
                    r_ |= 1 << b
            R.add(r_)
    return s, t, sorted(R), lit


def x162_inputs():
    for kind in ('ripple', 'cla', 'csel'):
        for s in (4, 6, 8, 10, 12):
            for t in (4, 16, 64):
                St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
                rng = random.Random(f'x150:{s}:{t}')
                extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
                Ru = sorted(set(St) | set(extra))
                Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    yield kind, s, t, tag, R, X154.rename(orig, f'x162:blind:{kind}:{s}:{t}:{tag}')


def x162(kw=None, out_tag=''):
    kw = json.loads(kw) if kw else {}
    OUT.mkdir(parents=True, exist_ok=True)
    old = {(r['kind'], r['s'], r['t'], r['R']): r for r in json.loads(Path('experiments/results/x162-other-adders/blind.json').read_text())['rows']}
    rows = []
    for kind, s, t, tag, R, cnf in x162_inputs():
        t0 = time.process_time()
        rec = recover_fast(cnf, **kw)
        cpu = time.process_time() - t0
        row = dict(kind=kind, s=s, t=t, R=tag, recover_cpu=round(cpu, 3), x162_cpu=old[(kind, s, t, tag)]['recover_cpu'], recovered=rec is not None)
        if rec:
            row['params_ok'] = rec[:3] == (s, t, R)
            row.update(X162.answer_and_check(cnf, rec))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(inputs=len(rows), recovered=sum(r['recovered'] for r in rows), params_ok=sum(r.get('params_ok', False) for r in rows),
             checked=sum(r.get('checked', False) for r in rows), cpu_total=round(sum(r['recover_cpu'] for r in rows), 1),
             x162_cpu_total=round(sum(r['x162_cpu'] for r in rows), 1), max_cpu=max(r['recover_cpu'] for r in rows),
             max_cpu_by_t={t: max(r['recover_cpu'] for r in rows if r['t'] == t) for t in (4, 16, 64)})
    s['params'] = kw
    (OUT / f'x162{out_tag}.json').write_text(json.dumps(dict(rows=rows, summary=s), indent=1))
    print(json.dumps(s, indent=1))


def gate(cnf):
    """Y11-chain shape: s >= 2 unit clauses and >= 2 width-s clauses over one variable set of size s (the end clauses)."""
    s = sum(len(c) == 1 for c in cnf)
    if s < 2:
        return False
    sets = Counter(frozenset(abs(l) for l in c) for c in cnf if len(c) == s)
    return any(n >= 2 and len(k) == s for k, n in sets.items())


def worker(cnf_path, truth, outdir, name):
    """v7k11c: v7k11 (= v7k6 without a class cache) with the blind adder route in front, behind gate(): recovery in an
    8 s slice, X150's answer as an oracle-cert-1 'rup' certificate (verified by v4) or a model (verify_model); any
    decline, slice expiry or failed check falls through to v7k11 unchanged on the same clock."""
    import hashlib
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x150_adder_route as X150
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    if gate(cnf):
        t0 = time.process_time()
        try:
            rec = V93.run_slice(lambda: recover_fast(cnf), 8.0)
        except (V93.Slice, TimeoutError):
            rec = None
        if rec:
            s, t, R, lit = rec
            verdict, cert, _ = X150.decide(s, t, R)
            key = {j * s + b + 1: ('x', j, b) for j in range(t + 1) for b in range(s)}
            key.update({(t + 1) * s + j: ('c', j) for j in range(1, t + 1)})
            out = Path(outdir)
            (out / f'{name}.cnf').write_bytes(raw)
            if verdict == 'SAT':
                A = {}
                for v, b in cert.items():
                    if v in key:
                        L = lit[key[v]]
                        A[abs(L)] = b == (L > 0)
                val = X162.Prop(cnf).run(A) or {}
                nv = max(abs(l) for c in cnf for l in c)
                p = out / f'{name}.model.json'
                p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if val.get(v)))))
                ok, why = VM.verify(p)
                ans, wrong = True, truth == 'False'
            else:
                lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
                (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
                p = out / f'{name}.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
                ok, why = V4.verify(p)
                ans, wrong = False, truth == 'True'
            r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
            say(attempt='adder_chain', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route='adder_chain', answer=ans, sha256=h)
                return
        else:
            say(attempt='adder_chain', result='declined', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x175_v7k11 as X175
    X175.worker(cnf_path, truth, outdir, name)


def fresh_inputs(d):
    """Renamed chains not used before: ripple / cla / csel, s = 6, 10, t = 32, 128, 256, UNSAT and SAT R as X150."""
    import hashlib
    import experiments.claude_w6_cold_union as W6
    d = Path(d)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    items = []
    for kind in ('ripple', 'cla', 'csel'):
        for s in (6, 10):
            for t in (32, 128, 256):
                St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
                rng = random.Random(f'x184:{s}:{t}')
                extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
                Ru = sorted(set(St) | set(extra))
                Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    cnf = X154.rename(orig, f'x184:fresh:{kind}:{s}:{t}:{tag}')
                    text = W6.dimacs([list(c) for c in cnf]).encode()
                    sid = f'{kind}_{s}_{t}_{tag}'
                    (d / 'src' / f'{sid}.cnf').write_bytes(text)
                    items.append(dict(id=sid, truth=tag == 'sat', sha256=hashlib.sha256(text).hexdigest(), path=str(d / 'src' / f'{sid}.cnf')))
    return items


def paired(d, w6):
    """v7k11c vs v7k11 on the fresh chains and on the W6 sources that pass gate(); 10 s, one cold process each."""
    from concurrent.futures import ThreadPoolExecutor
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    items = fresh_inputs(d)
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    for s_ in srcs:
        pth = Path(w6) / 'src' / f"{s_['id']}.cnf"
        if gate([tuple(c) for c in VM.read_dimacs(pth.read_bytes())]):
            items.append(dict(id=f"w6_{s_['id']}", name=s_['aliases'][0]['name'], truth=s_.get('truth'), sha256=s_['sha256'], path=str(pth)))
    certs = Path(d) / 'certs'
    certs.mkdir(exist_ok=True)

    def pair(t_):
        i, it = t_
        res = {}
        for a in (('v7k11c', 'v7k11') if i % 2 == 0 else ('v7k11', 'v7k11c')):
            mod = 'experiments.claude_x184_fast_recovery' if a == 'v7k11c' else 'experiments.claude_x175_v7k11'
            res[a] = V7J.call_full(mod, Path(it['path']), str(it['truth']), certs, f"{it['id']}__{a}")
        return dict(it, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            print(json.dumps(dict(id=r['id'], truth=r['truth'], v7k11c=(r['v7k11c']['result'], r['v7k11c']['route'], r['v7k11c']['cpu']),
                                  v7k11=(r['v7k11']['result'], r['v7k11']['route'], r['v7k11']['cpu']))), flush=True)
    (OUT / 'paired.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    fr = [r for r in rows if not r['id'].startswith('w6_')]
    s = dict(fresh=dict(n=len(fr), v7k11c=sum(ok(r, 'v7k11c') for r in fr), v7k11=sum(ok(r, 'v7k11') for r in fr),
                        by_t={t: dict(v7k11c=sum(ok(r, 'v7k11c') for r in fr if f'_{t}_' in r['id']), v7k11=sum(ok(r, 'v7k11') for r in fr if f'_{t}_' in r['id'])) for t in (32, 128, 256)},
                        chain_route_cpu=sorted(r['v7k11c']['cpu'] for r in fr if r['v7k11c']['route'] == 'adder_chain')),
             w6_gated=[(r['name'], r['v7k11c']['result'], r['v7k11c']['route'], r['v7k11c']['cpu'], r['v7k11']['result'], r['v7k11']['cpu']) for r in rows if r['id'].startswith('w6_')],
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('v7k11c', 'v7k11')),
             rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in rows for a in ('v7k11c', 'v7k11')))
    (OUT / 'paired.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'x162':
        x162(*sys.argv[2:4])
    elif sys.argv[1] == 'paired':
        paired(*sys.argv[2:4])
    elif sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
