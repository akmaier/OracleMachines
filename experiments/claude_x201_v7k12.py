"""X201: the consolidated candidate v7k12 (every addition proposed for review), frozen, and its worker.

v7k12 = v7k11taf (X195: X191's memoizations + X188's v7k11tao) with:
  1 X192's 'ordering' certificate (verifier v8) in place of X185's O(n^2)-line RUP proof (same V95 detection)
  2 X196's sat_shape-gated 1 s raw-CDCL slice, evaluated on the policy's own parse (a parse memo: every later
    VM.read_dimacs of the same bytes returns the first parse, so no route parses twice)
  3 X203's adder route (X198's FastProp recovery in a 1 s slice; X150's lemma certificate / model, verifier v1 /
    verify_model)
  4 then X188's chain unchanged: X172's transcript route with X187's gate -> v7k11 -> v7k6 with X170's adaptive probSAT
Route order: ordering (v8) -> sat_shape CDCL slice -> adder route -> transcript -> v7k11 / v7k6. One 10 s CPU clock.
Not included: X200's gated 5 s probSAT slot (not adoptable: +9 -4), X204's direct drop_pred model (covered at
n <= 50 by 2), X193 (no gain at rate >= 1).
The W6 regression run is experiments/claude_x201_w6.py (AA1's harness, as X194).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x201_v7k12 freeze
  python3 -m experiments.claude_x201_v7k12 one CNF TRUTH OUTDIR NAME   (v7k12 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X201.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x201-v7k12')
PROTOCOL = OUT / 'protocol.json'
CDCL_SLICE = 1.0
ADDER_SLICE = 1.0
FILES = ['experiments/claude_x201_v7k12.py', 'experiments/claude_x201_w6.py', 'experiments/claude_x195_heldout2.py', 'experiments/claude_x188_heldout.py',
         'experiments/claude_x191_tree_decline.py', 'experiments/claude_x192_ordering_kind.py', 'experiments/claude_x196_narrow_cdcl.py',
         'experiments/claude_x189_cdcl_first.py', 'experiments/claude_x203_adder_route.py', 'experiments/claude_x198_local_probing.py',
         'experiments/claude_x190_end_candidates.py', 'experiments/claude_x185_ordering_route.py', 'experiments/claude_x187_gate_budget.py',
         'experiments/claude_x172_policy.py', 'experiments/claude_x172_transcript_kind.py', 'experiments/claude_x160_weighted_probsat.py',
         'experiments/claude_x175_v7k11.py', 'experiments/claude_x153_v7k6_portfolio.py', 'experiments/claude_x125_policy_v7i.py',
         'experiments/claude_v95_ordering_proofs.py', 'experiments/claude_x150_adder_route.py',
         'verifier/verify_certificate_v8.py', 'verifier/verify_certificate_v7.py', 'verifier/verify_certificate_v6.py',
         'verifier/verify_certificate_v4.py', 'verifier/verify_certificate.py', 'verifier/verify_model.py']


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x191_tree_decline as X191
    import experiments.claude_x192_ordering_kind as X192
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate as VC
    import verify_certificate_v8 as V8
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    orig_read = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else orig_read(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    X191.install()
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
    # 1 ordering principle: V95 detection, v8 'ordering' certificate
    t0 = time.process_time()
    d = V95.detect(cnf)
    say(attempt='ordering_detect', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(X192.cert_for(d[0], d[1], raw)))
        ok, why = V8.verify(p)
        if done('ordering8', ok, why, False, t0):
            return
    # 2 sat_shape-gated raw CDCL slice
    t0 = time.process_time()
    shape = bool(Y2.sat_shape_v4(cnf))
    say(attempt='sat_shape_gate', result='fired' if shape else 'none', route_cpu=round(time.process_time() - t0, 3))
    if shape:
        t0 = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), CDCL_SLICE)
        except (V93.Slice, TimeoutError):
            r = None
        if r and r[0] in ('SAT', 'UNSAT'):
            (out / f'{name}.cnf').write_bytes(raw)
            if r[0] == 'SAT':
                p = out / f'{name}.model.json'
                p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in r[1].items() if b))))
                ok, why = VM.verify(p)
            else:
                (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in r[1]))
                p = out / f'{name}.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
                ok, why = VC.verify(p)
            if done('cdcl_first', ok, why, r[0] == 'SAT', t0):
                return
        else:
            say(attempt='cdcl_first', result='slice', route_cpu=round(time.process_time() - t0, 3))
    # 3 adder route: X198's blind recovery in a 1 s slice; X150's certificate (as X203.route, without nested slices)
    if any(len(c) == 1 for c in cnf):
        import experiments.claude_x150_adder_route as X150
        import experiments.claude_x162_other_adders as X162
        import experiments.claude_x198_local_probing as X198
        t0 = time.process_time()
        try:
            rec = V93.run_slice(lambda: X198.recover_x198(cnf), ADDER_SLICE)
        except (V93.Slice, TimeoutError):
            rec = 'slice'
        if rec in (None, 'slice'):
            say(attempt='adder', result='declined' if rec is None else 'slice', route_cpu=round(time.process_time() - t0, 3))
        else:
            s_, t_, R, lit = rec
            verdict, cert, _ = X150.decide(s_, t_, R)
            x = lambda j, b: j * s_ + b + 1
            cv = lambda j: (t_ + 1) * s_ + j
            key = {x(j, b): ('x', j, b) for j in range(t_ + 1) for b in range(s_)} | {cv(j): ('c', j) for j in range(1, t_ + 1)}
            (out / f'{name}.cnf').write_bytes(raw)
            if verdict == 'SAT':
                A = {}
                for v, b in cert.items():
                    if v in key and key[v] in lit:
                        L = lit[key[v]]
                        A[abs(L)] = b == (L > 0)
                val = X162.Prop(cnf).run(A) or {}
                p = out / f'{name}.model.json'
                p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in val.items() if b))))
                ok, why = VM.verify(p)
            else:
                lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
                (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
                p = out / f'{name}.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
                ok, why = VC.verify(p)
            if done('adder', ok, why, verdict == 'SAT', t0):
                return
    # 4 X188's chain from the transcript route on (X185's ordering route is skipped: step 1 covers it)
    import experiments.claude_x109_local_search as X109
    import experiments.claude_x160_weighted_probsat as X160
    X109.probsat = lambda cnf_, rng, say=None: X160.wprobsat(cnf_, [1] * len(cnf_), rng, float('inf'), True)
    import experiments.claude_x187_gate_budget as X187
    import experiments.claude_x172_policy as P
    P.which_gate = X187.which_gate2
    P.worker(cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X201', candidate='v7k12 = ordering (v8) -> sat_shape CDCL 1 s -> adder route -> X172 transcript (X187 gate) -> v7k11 -> v7k6 (adaptive probSAT), X191 memoizations, one parse',
                                        comparator='v7j', limit_cpu=10, files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(PROTOCOL.read_text())


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        worker(*sys.argv[2:6])
