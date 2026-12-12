"""X101: one-clock policy v8 = X105's v7 + X88's hole-guided model as a guarded 1 s SAT pre-step (after X88 / X95 / X104).

Change against v7 (everything else copied from claude_x105_policy_v7.py):
  - step 1 (sat-shape inputs), before pair-first: X88's hole-guided model
    in a 1.0 s slice, route 'hole_model'. Guard (X95): at least 2 pigeon
    clauses and at least 2 holes, every hole capacity >= 1; capacity per
    canon_signed class by X88's UP probe; capacitated matching; leaves fixed
    and V89 completes; the model is checked by verify_model.py. A decline,
    a failed completion or the slice falls through to pair-first unchanged
    (X88: on tree-counter SAT sources faster than pair-first, median 0.56
    vs 0.92 s on W24's totalizers; 0 models on UNSAT in X88 / X104)
Paired and interleaved with v7 (X105's frozen worker) on W6, W24, W94, X26,
W114, X83's 299 controls, X96's and X102's panels, 3 jobs, venv2.
Frozen in x101-policy-v8/manifest.json.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x101_policy_v8 freeze
  python3 -m experiments.claude_x101_policy_v8 run W6DIR W24DIR W94DIR X26DIR W114DIR X83DIR X96PANELDIR X102PANELDIR
  python3 -m experiments.claude_x101_policy_v8 one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X101 (derived from X105).
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x101-policy-v8')
SHAPE_CANON_MAX_LOCAL = 1200                            # X105: ordering <= 1.4 s up to 1,135 local clauses on X102's mixes
CANON_MAX_LOCAL = 1100                                  # X96: ordering <= 1.1 s up to 1,034 local clauses, 3.2-4.7 s at 1,295
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
FILES = ['experiments/claude_x101_policy_v8.py', 'experiments/claude_x105_policy_v7.py', 'experiments/claude_x88_counter_model.py', 'experiments/claude_x99_policy_v6.py', 'experiments/claude_x93_policy_v5.py', 'experiments/claude_x98_batch_recovery.py', 'experiments/claude_x87_fast_canon.py', 'experiments/claude_x86_policy_v4.py', 'experiments/claude_x90_binary_fallback.py', 'experiments/claude_x85_policy_v3.py', 'experiments/claude_w116_tree_recognition.py',
         'experiments/claude_w89_adder_tree_counter.py', 'experiments/claude_x59_combined_policy.py', 'experiments/claude_x57_pair_first_route.py',
         'experiments/claude_x53_pair_first_revise.py', 'experiments/claude_x56_p0_prefilter.py', 'experiments/claude_x47_prefiltered_construct.py',
         'experiments/claude_x68_sat_shape_guard.py', 'experiments/claude_x73_counter_choice.py', 'experiments/claude_x54_trimmed_hole_proof.py',
         'experiments/claude_x60_shape_classes.py', 'experiments/claude_x46_shuffle_recovery.py', 'experiments/claude_x41_renamed_heldout.py',
         'experiments/claude_x43_signed_sharing.py', 'experiments/claude_x1_one_clock.py', 'experiments/claude_v89_fast_cdcl.py',
         'verifier/verify_certificate.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_model.py']


def xor_triples(cnf):
    """True if some three variables carry the four clauses of one parity (an XOR gadget, as in adders' sum bits):
    W116's lemma search is slow there (X86 check: 5-307 s on W6 adders) while X46's construct handles them."""
    by = {}
    for c in cnf:
        if len(c) == 3 and len({abs(l) for l in c}) == 3:
            s = tuple(sorted(c, key=abs))
            by.setdefault(tuple(abs(l) for l in s), set()).add(tuple(l > 0 for l in s))
    return any(sum(1 for p in ps if sum(p) % 2 == 0) == 4 or sum(1 for p in ps if sum(p) % 2 == 1) == 4 for ps in by.values())


def sat_shape_v4(cnf):
    """X57's sat-shape test with ">= L" instead of ">= L + 1" clauses of the longest length L (X82)."""
    cnt = Counter(len(c) for c in cnf)
    cand = [L for L, c in cnt.items() if L >= 2 and c >= L]
    if not cand:
        return False
    L = max(cand)
    return cnt[L] % L == 0 and 1 <= cnt[L] // L <= 8


def say(**kw):
    print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)


def worker(cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x41_renamed_heldout as X41
    import experiments.claude_x43_signed_sharing as X43
    import experiments.claude_x46_shuffle_recovery as X46
    import experiments.claude_x47_prefiltered_construct as X47
    import experiments.claude_x48_shape_construct as X48
    import experiments.claude_x53_pair_first_revise as X53
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x57_pair_first_route as X57
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    import experiments.claude_x68_sat_shape_guard as X68
    import experiments.claude_x73_counter_choice as X73
    import experiments.claude_w116_tree_recognition as W116
    import experiments.claude_x90_binary_fallback as X90
    import experiments.claude_x88_counter_model as X88
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    import experiments.claude_x98_batch_recovery as X98
    import experiments.claude_x87_fast_canon as X87
    import experiments.claude_x60_shape_classes as X60
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)                                      # X64: one parse for every stage
    orig_read = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else orig_read(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    out = Path(outdir)

    def sliced(fn, s):
        try:
            return V93.run_slice(fn, s)
        except (V93.Slice, TimeoutError):
            return None
        except Exception as e:
            say(error=repr(e)[:200])
            return None

    def finish_cert(route, cert, t0):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
        ok, why = V4.verify(p)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if wrong else 'rejected'
        say(attempt=route, result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route=route, answer=False, sha256=h)
            return True
        return False
    if sat_shape_v4(cnf):                                             # 1 (X82: >= L longest clauses)
        low = not X68.guard(cnf)                                      # X72: shorter pair slice on low-coverage sources
        say(attempt='sat_shape', result='passed', low_coverage=low)

        def hole_model():                                         # v8: X88's hole-guided model, guarded (X95)
            fam, holes = X60.holes_of(cnf)
            if len(fam) < 2 or len(holes) < 2:
                return None
            by, cap = {}, []
            for hh in holes:
                key = V4.canon_signed(hh['lits'], hh['local'])
                if key not in by:
                    by[key] = X88.capacity(hh['lits'], hh['local'], VC)
                cap.append(by[key])
            if min(cap) < 1:
                return None
            got = X88.place([list(pp) for pp in fam], holes, cap)
            if got is None:
                return None
            chosen = {l for _, l in got}
            units = [(l,) if l in chosen else (-l,) for hh in holes for l in hh['lits']]
            st, model = V89.cdcl(cnf + units, Counter())
            return model if st == 'SAT' else None
        t0 = time.process_time()
        model = sliced(hole_model, 1.0)
        if model is None:
            say(attempt='hole_model', result='none', route_cpu=round(time.process_time() - t0, 3))
        else:
            (out / f'{name}.cnf').write_bytes(raw)
            p = out / f'{name}.model.json'
            nv = max(abs(l) for c in cnf for l in c)
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if model.get(v)))))
            ok, why = VM.verify(p)
            wrong = truth == 'False'
            r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
            say(attempt='hole_model', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route='hole_model', answer=True, sha256=h)
                return
        for mode, sl in (('pair', 3.0 if low else 5.5), ('any', 1.0)):
            X53.SEED_MODE = mode
            t0 = time.process_time()
            model = sliced(lambda: X53.solve(cnf, Counter(), random.Random(57)), sl)
            if model is None:
                say(attempt=f'pair_first_{mode}', result='none', route_cpu=round(time.process_time() - t0, 3))
                continue
            (out / f'{name}.cnf').write_bytes(raw)
            p = out / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
            ok, why = VM.verify(p)
            wrong = truth == 'False'
            r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
            say(attempt=f'pair_first_{mode}', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route=f'pair_first_{mode}', answer=True, sha256=h)
                return
            break
    ok, why = X56.p0(cnf)                                             # 2
    say(attempt='p0', result='passed' if ok else 'declined', reason=why)
    if ok:
        t0 = time.process_time()
        try:
            ok, why = X47.prefilter(cnf)
        except Exception as e:
            ok, why = False, repr(e)[:100]
        say(attempt='prefilter', result='passed' if ok else 'declined', reason=why, route_cpu=round(time.process_time() - t0, 3))
        if ok or why == 'P3':                                         # X74: unequal holes go on to construct / shape classes
            t0 = time.process_time()                                  # 2b: W116 blind tree recognition (not on XOR gadgets)
            xr = xor_triples(cnf)                                     # v5: XOR gadgets get X90's binary-value lemmas
            route = 'tree_binary' if xr else 'tree'
            W116.recover = X98.recover                                # v6: batch leftover placement (X98)

            def tree():                                               # v6: holes once; canonical order only on split classes
                base = X60.holes_of
                fam, holes = base(cnf)
                split = len({V4.canon_signed(h['lits'], h['local']) for h in holes}) > 1
                if split and holes and max(len(h['local']) for h in holes) <= CANON_MAX_LOCAL:
                    st_, kn_ = Counter(), set()
                    holes = [dict(zip(('lits', 'local'), X87.order_hole(h['lits'], h['local'], st_, kn_))) for h in holes]
                    tag[0] = '+canon'
                X60.holes_of = lambda c: (fam, holes)
                try:
                    return X90.construct(cnf) if xr else W116.construct(cnf)
                finally:
                    X60.holes_of = base
            tag = ['']
            res = sliced(tree, 5.0)
            route += tag[0]
            if res is not None and res[0] is not None:
                if finish_cert(route, res[0], t0):
                    return
            else:
                say(attempt=route, result='slice' if res is None else 'declined',
                    stage=(res or (None, {}))[1].get('stage'), route_cpu=round(time.process_time() - t0, 3))
            X41.extend()                                              # 3
            t0 = time.process_time()
            res = sliced(lambda: X46.recover(cnf, want_g=True), 5.0)
            if res is not None and res[0] is not None:
                body, G = res[0]
                if finish_cert('construct', X43.signed_cert(body, G), t0):
                    return
            else:
                say(attempt='construct', result='slice' if res is None else 'declined', route_cpu=round(time.process_time() - t0, 3))
            t0 = time.process_time()                                  # 4
            def shape():                                              # v7: canonical order on split classes, as in the tree slice
                base = X60.holes_of
                fam, holes = base(cnf)
                split = len({V4.canon_signed(h['lits'], h['local']) for h in holes}) > 1
                if split and holes and max(len(h['local']) for h in holes) <= SHAPE_CANON_MAX_LOCAL:
                    st_, kn_ = Counter(), set()
                    holes = [dict(zip(('lits', 'local'), X87.order_hole(h['lits'], h['local'], st_, kn_))) for h in holes]
                    stag[0] = '+canon'
                X60.holes_of = lambda c: (fam, holes)
                try:
                    return X73.construct(cnf, 'tree')
                finally:
                    X60.holes_of = base
            stag = ['']
            res = sliced(shape, 5.0)                                  # X73 / X74: tree-counter shape classes, 5 s
            if res is not None and res[0] is not None:
                if finish_cert('shape' + stag[0], res[0], t0):
                    return
            else:
                say(attempt='shape' + stag[0], result='slice' if res is None else 'declined',
                    stage=(res or (None, {}))[1].get('stage'), route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x1_one_clock as X1                     # 5
    X1.worker('w6order', cnf_path, truth, outdir, name)            # v3: X1's w6order plan, no raw-order slice


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, policy='v8: v7 + X88 hole-guided model (guarded, 1 s) before pair-first on sat-shape inputs; paired with v7 on W6 + W24 / W94 / X26 / W114 + X83 controls + X96 + X102 panels',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x101(pdir, row):
    d = Path(pdir) / 'certs_x101'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x101'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x101_policy_v8', 'one',
                         str(Path(pdir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=float(LIMIT) if to else None, stderr=None if to else pr.stderr[-300:])


def run(*dirs):
    import experiments.claude_u1_union as U
    import experiments.claude_x105_policy_v7 as X105
    for m in (MANIFEST, X105.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    log = OUT / 'run.jsonl'
    done = {(json.loads(l)['panel'], json.loads(l)['id']) for l in log.open()} if log.exists() else set()
    panels = ('w6', 'w24', 'w94', 'x26', 'w114', 'x83', 'x96', 'x102')
    items = []
    for panel, d in zip(panels, dirs):
        for s_ in json.loads((Path(d) / 'sources.json').read_text()):
            if (panel, s_['id']) not in done:
                items.append((panel, d, s_['id'], s_.get('truth')))

    def pair(t):
        i, (panel, d, sid, truth) = t
        row = dict(id=sid, truth=str(truth))
        res = {}
        for a in (('x101', 'x105') if i % 2 == 0 else ('x105', 'x101')):
            r = one_x101(d, row) if a == 'x101' else X105.one_x105(d, row)
            res[a] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
        return dict(panel=panel, id=sid, truth=truth, **res)
    with ThreadPoolExecutor(3) as ex, log.open('a') as f:
        for row in ex.map(pair, enumerate(items)):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for panel in panels + ('all',):
        g = rows if panel == 'all' else [r for r in rows if r['panel'] == panel]
        plus = sum(ok(r, 'x101') and not ok(r, 'x105') for r in g)
        minus = sum(ok(r, 'x105') and not ok(r, 'x101') for r in g)
        n = plus + minus
        p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
        s[panel] = dict(n=len(g), x101=sum(ok(r, 'x101') for r in g), x105=sum(ok(r, 'x105') for r in g), x101_only=plus, x105_only=minus,
                        sign_test_p=p, gains_by_route=dict(Counter(r['x101']['route'] for r in g if ok(r, 'x101') and not ok(r, 'x105'))),
                        losses_by_x105_route=dict(Counter(r['x105']['route'] for r in g if ok(r, 'x105') and not ok(r, 'x101'))),
                        tree_route=sum(r['x101']['route'] == 'tree' and ok(r, 'x101') for r in g), tree_binary_route=sum((r['x101']['route'] or '').startswith('tree_binary') and ok(r, 'x101') for r in g), canon_route=sum((r['x101']['route'] or '').endswith('+canon') and ok(r, 'x101') for r in g), hole_model_route=sum(r['x101']['route'] == 'hole_model' and ok(r, 'x101') for r in g), sat_cpu_delta=round(sum(r['x101']['cpu'] - r['x105']['cpu'] for r in g if r['truth'] is True and ok(r, 'x101') and ok(r, 'x105')), 1), shape_canon_route=sum(r['x101']['route'] == 'shape+canon' and ok(r, 'x101') for r in g),
                        wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('x105', 'x101')),
                        errors=sum(r[a]['result'] == 'error' for r in g for a in ('x105', 'x101')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(*sys.argv[2:10])
