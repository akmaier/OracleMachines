"""X238: v7k18b = v7k18a without its two costs measured in X238's first runs.

v7k18a (experiments/claude_x238_v7k18a.py) ran its own parse / ordering / drop_pred / adder step and then re-entered
X227's worker, which set everything up again (+0.47 s on wphp_adder_3_64, 280 k clauses, which v7k17 certifies at 9.68 s:
X238's one stable W6 loss); and on SAT chains it computed AA5.direct's reachable sets once to decide and again inside
X150.decide (ripple_12_200_sat_plain: 1 / 3 vs 3 / 3).
v7k18b = X227's worker body (one setup, as v7k17 runs it, with X237's hall route and X226's V95 memo) with only the
adder step replaced:
  slice      min(max(1 s, clauses / 2,000), 9 s - CPU used) (as v7k18a)
  decide     AA5.direct once; SAT: X150.decide's SAT branch on those sets and links (no second direct)
  UNSAT      X234.build_cert -> oracle-cert-11, checked in process by v11 (route adder11); on a rejection X150's RUP
             certificate (route adder)
Measured exactly as v7k18a (experiments/claude_x238_v7k18a.py run / claude_x238_w6.py) with ARMS replaced, results in
experiments/results/x238-v7k18a/b/.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x238b_v7k18b one CNF TRUTH OUTDIR NAME   (v7k18b worker)
  python3 -m experiments.claude_x238b_v7k18b run WORK x225-heldout6=DIR x228-heldout7=DIR x237-heldout8=DIR
  python3 -m experiments.claude_x238b_v7k18b w6 W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task X238.
"""
import hashlib
import json
from pathlib import Path
import sys
import time


def sat_model(s, t, R, S, links, c, x):
    w = min(S[-1] - set(R))
    model = {}
    for j in range(t, 0, -1):
        v, e, val = links[j][w]
        model.update(val)
        model[c(j)] = bool(e)
        w = v
    for b in range(s):
        model.setdefault(x(0, b), False)
    return model


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x236_hall_csp_route as X236
    X236.PROBSAT_FULL[0] = True
    X212.worker = X236.hall_worker
    import experiments.claude_x225_v7k15 as X225
    X225.install()
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x150_adder_route as X150
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x192_ordering_kind as X192
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x204_drop_pred as X204
    import experiments.claude_x222_ordering_index as X222
    import experiments.claude_x234_chain_cert as X234
    import verify_certificate as VC
    import verify_certificate_v10 as V10
    import verify_certificate_v11 as V11
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    fast = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else fast(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    out = Path(outdir)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)

    def done(route, ok, why, ans, t0):
        wrong = truth in ('True', 'False') and (truth == 'True') != ans
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt=route, result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route=route, answer=ans, sha256=h)
            return True
        for q in out.glob(f'{name}.*'):
            q.unlink()
        return False
    # 1 ordering (X225 / X227), with X226's memo for X201's later V95.detect
    t0 = time.process_time()
    d = X222.fast_detect([c for c in cnf if len(c) >= 2])
    V95.detect = lambda c_, _d=d: _d
    say(attempt='ordering_detect10', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        (out / f'{name}.cnf').write_bytes(raw)
        cert = X192.cert_for(d[0], d[1], raw)
        (out / f'{name}.cert.json').write_text(json.dumps(cert))
        idx = {tuple(sorted(set(c))) for c in cnf}
        ok, why = (True, None) if () in idx else V10.check_ordering(idx, cert)
        if done('ordering10', ok, why, False, t0):
            return
    # 2 direct drop_pred model (X227)
    t0 = time.process_time()
    m = X204.direct(cnf)
    say(attempt='drop_pred_direct16', result='fired' if m else 'none', route_cpu=round(time.process_time() - t0, 3))
    if m is not None:
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in m.items() if b))))
        ok, why = VM.verify(p)
        if done('drop_pred_direct', ok, why, True, t0):
            return
    # 3 adder route: clock-sized recognition slice, one AA5.direct, v11 certificate for UNSAT
    rec = None
    if any(len(c) == 1 for c in cnf):
        t0 = time.process_time()
        sl = min(max(1.0, len(cnf) / 2000), 9.0 - time.process_time())
        if sl >= 0.5:
            try:
                rec = V93.run_slice(lambda: X198.recover_x198(cnf), sl)
            except (V93.Slice, TimeoutError):
                rec = None
        say(attempt='adder18', result='recognized' if rec else 'none', slice=round(sl, 3), route_cpu=round(time.process_time() - t0, 3))
        if rec:
            s_, t_, R, lit = rec
            _, xf, cf, S, links, _, _ = AA5.direct('adder', s_, t_, R)
            key = {xf(j, b): ('x', j, b) for j in range(t_ + 1) for b in range(s_)} | {cf(j): ('c', j) for j in range(1, t_ + 1)}
            (out / f'{name}.cnf').write_bytes(raw)
            if not S[-1] <= set(R):
                A = {}
                for v, b in sat_model(s_, t_, R, S, links, cf, xf).items():
                    if v in key and key[v] in lit:
                        L = lit[key[v]]
                        A[abs(L)] = b == (L > 0)
                val = X162.Prop(cnf).run(A) or {}
                p = out / f'{name}.model.json'
                p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in val.items() if b))))
                ok, why = VM.verify(p)
                if done('adder', ok, why, True, t0):
                    return
            else:
                cert = X234.build_cert(cnf, rec, h)
                p = out / f'{name}.cert.json'
                p.write_text(json.dumps(cert))
                ok, why = V11.verify_read(raw, cert)
                if done('adder11', ok, why, False, t0):
                    return
                (out / f'{name}.cnf').write_bytes(raw)
                verdict, lines_, _ = X150.decide(s_, t_, R)
                lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in lines_]
                (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
                p = out / f'{name}.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
                ok, why = VC.verify(p)
                if done('adder', ok, why, False, t0):
                    return
    # 4 the rest of v7k15's chain (X220's worker), early decisions not recomputed (as X227)
    X204.direct = lambda c_, _m=m: _m
    X198.recover_x198 = lambda c_, *a, _r=rec, **kw: _r
    import experiments.claude_x220_probsat_first as X220
    X220.worker(cnf_path, truth, outdir, name)


def main():
    import experiments.claude_x238_v7k18a as A
    if sys.argv[1] == 'run':
        A.ARMS.clear()
        A.ARMS.update({'v7k18a': 'experiments.claude_x238b_v7k18b', 'v7k17': 'experiments.claude_x237_v7k17'})
        A.OUT = A.OUT / 'b'
        A.run(sys.argv[2], *sys.argv[3:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS['v7k18a'] = 'experiments.claude_x238b_v7k18b'
        W.OUT = Path('experiments/results/x238-v7k18a/b/w6')
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])


if __name__ == '__main__':
    main()
