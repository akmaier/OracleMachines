"""X116: policy v7h = X124's v7g with a 2 s probSAT slice inside X1's plan (SAT witness, after X109 / X120).

X109 / X120: X109's frozen probSAT answers SAT sources CDCL misses (6 on W6, every naive planted instance, most
q-hidden ones) and never answers UNSAT. v7h = v7g with X1's w6order plan changed from w8 (1.5 s) -> v67 (4.5 s) -> CDCL
to w8 (1.5 s) -> v67 (4.5 s) -> probSAT (2 s) -> CDCL: probSAT runs only after both structural routes fail, its
model is verified by verify_model like every X1 model, and on UNSAT it costs its 2 s slice. Everything before X1's
plan is v7g's code, copied. Frozen in x116-policy-v7h/manifest.json before the run.
Panel (W6): the 302 sources on which v7 (X105) ended in X1's CDCL or timed out (the only sources whose path can reach
the new slice when v7g's earlier routes behave as v7's), plus 30 sources v7 certified by w8 / v67 (seeded sample,
identity control). Paired cold against v7g.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x116_policy_v7h freeze
  python3 -m experiments.claude_x116_policy_v7h run WORKDIR W6DIR
  python3 -m experiments.claude_x116_policy_v7h one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X116 (derived from X124).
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

OUT = Path('experiments/results/x116-policy-v7h')
SHAPE_CANON_MAX_LOCAL = 2200                            # X105: ordering <= 1.4 s up to 1,135 local clauses on X102's mixes
CANON_MAX_LOCAL = 2200                                  # X96: ordering <= 1.1 s up to 1,034 local clauses, 3.2-4.7 s at 1,295
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
FILES = ['experiments/claude_x116_policy_v7h.py', 'experiments/claude_x109_local_search.py', 'experiments/claude_x124_policy_v7g.py', 'experiments/claude_x123_policy_v7f.py', 'experiments/claude_x122_canon_renumber.py', 'experiments/claude_x118_mixed_frontier.py', 'experiments/claude_x115_policy_v7e.py', 'experiments/claude_x103_target_cells.py', 'experiments/claude_x113_policy_v7d.py', 'experiments/claude_x108_incremental_canon.py', 'experiments/claude_y2_policy_v7b.py', 'experiments/claude_x105_policy_v7.py', 'experiments/claude_x99_policy_v6.py', 'experiments/claude_x93_policy_v5.py', 'experiments/claude_x98_batch_recovery.py', 'experiments/claude_x87_fast_canon.py', 'experiments/claude_x86_policy_v4.py', 'experiments/claude_x90_binary_fallback.py', 'experiments/claude_x85_policy_v3.py', 'experiments/claude_w116_tree_recognition.py',
         'experiments/claude_w89_adder_tree_counter.py', 'experiments/claude_x59_combined_policy.py', 'experiments/claude_x57_pair_first_route.py',
         'experiments/claude_x53_pair_first_revise.py', 'experiments/claude_x56_p0_prefilter.py', 'experiments/claude_x47_prefiltered_construct.py',
         'experiments/claude_x68_sat_shape_guard.py', 'experiments/claude_x73_counter_choice.py', 'experiments/claude_x54_trimmed_hole_proof.py',
         'experiments/claude_x60_shape_classes.py', 'experiments/claude_x46_shuffle_recovery.py', 'experiments/claude_x41_renamed_heldout.py',
         'experiments/claude_x43_signed_sharing.py', 'experiments/claude_x1_one_clock.py', 'experiments/claude_v89_fast_cdcl.py',
         'verifier/verify_certificate.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_model.py']


def inv_key(lits, local, rounds=3):
    """Isomorphism invariant of a hole: colour refinement on its clause-literal graph (literal nodes v / -v linked;
    pigeon literals start as occ / nocc, auxiliaries as aux; clauses by length); returns the sorted final colour multiset."""
    pig = {abs(l): l for l in lits}
    occ = {}
    for i, c in enumerate(local):
        for l in c:
            occ.setdefault(l, []).append(i)
    nodes = {x for c in local for l in c for x in (l, -l)} | {x for l in lits for x in (l, -l)}
    lc = {x: (0 if abs(x) in pig and x == pig[abs(x)] else 1 if abs(x) in pig else 2) for x in nodes}
    cc = {i: len(c) for i, c in enumerate(local)}
    for _ in range(rounds):
        cc = {i: hash((cc[i], tuple(sorted(lc[l] for l in c)))) for i, c in enumerate(local)}
        lc = {x: hash((lc[x], tuple(sorted(cc[i] for i in occ.get(x, ()))), lc[-x])) for x in nodes}
    return (len(local), tuple(sorted(cc.values())), tuple(sorted(lc.values())))


def artificial_split(holes, V4):
    src = len({V4.canon_signed(h['lits'], h['local']) for h in holes})
    return src > 1 and src > len({inv_key(h['lits'], h['local']) for h in holes})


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
    import experiments.claude_x98_batch_recovery as X98
    import experiments.claude_x103_target_cells as X87        # X115: X103's search, first-largest target cell
    X87.RULE[0] = 'first_largest'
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

            def shape():                                              # v7: canonical order on split classes, as in the tree slice
                base = X60.holes_of
                fam, holes = base(cnf)
                split = artificial_split(holes, V4)              # Y2: only an artificial split
                if split and holes and max(len(h['local']) for h in holes) <= SHAPE_CANON_MAX_LOCAL:
                    st_, kn_ = Counter(), set()
                    holes = [dict(zip(('lits', 'local'), X87.order_hole(h['lits'], h['local'], st_, kn_))) for h in holes]
                    stag[0] = '+canon'
                    import experiments.claude_x122_canon_renumber as X122    # X123: pigeon walk per class
                    cls_ = {}
                    for i, h in enumerate(holes):
                        cls_.setdefault(V4.canon_signed(h['lits'], h['local']), []).append(i)
                    for members in cls_.values():
                        perm = X122.walk(holes[members[0]])
                        for i in members:
                            holes[i] = dict(lits=[holes[i]['lits'][j] for j in perm], local=holes[i]['local'])
                X60.holes_of = lambda c: (fam, holes)
                try:
                    return X73.construct(cnf, 'tree')
                finally:
                    X60.holes_of = base
            stag = ['']
            shape_done = False
            fam_g, holes_g = X60.holes_of(cnf)                        # X124: shape route first on mixed-class instances
            if holes_g and len({inv_key(h['lits'], h['local']) for h in holes_g}) > 1:
                shape_done = True
                t0 = time.process_time()
                res = sliced(shape, 8.0)
                if res is not None and res[0] is not None:
                    if finish_cert('shape_first' + stag[0], res[0], t0):
                        return
                else:
                    say(attempt='shape_first' + stag[0], result='slice' if res is None else 'declined',
                        stage=(res or (None, {}))[1].get('stage'), route_cpu=round(time.process_time() - t0, 3))

            def tree():                                               # v6: holes once; canonical order only on split classes
                base = X60.holes_of
                fam, holes = base(cnf)
                split = artificial_split(holes, V4)              # Y2: only an artificial split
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
            stag = ['']
            res = sliced(shape, 5.0) if not shape_done else 'skip'   # X73 / X74: tree-counter shape classes, 5 s
            if res == 'skip':
                pass
            elif res is not None and res[0] is not None:
                if finish_cert('shape' + stag[0], res[0], t0):
                    return
            else:
                say(attempt='shape' + stag[0], result='slice' if res is None else 'declined',
                    stage=(res or (None, {}))[1].get('stage'), route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x1_one_clock as X1                     # 5
    X1.PLANS['w6order_ps'] = [('w8', 1.5), ('v67', 4.5), ('probsat', 2.0), ('cdcl', None)]   # X116: probSAT slice
    base_decide = X1.decide

    def decide(route, cnf_, work):
        if route == 'probsat':
            import experiments.claude_x109_local_search as X109
            model, _ = X109.probsat([tuple(c) for c in cnf_], random.Random(f'x116:{h}'))
            return True, model, 'probsat'
        return base_decide(route, cnf_, work)
    X1.decide = decide
    X1.worker('w6order_ps', cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, policy='v7h: v7g with a 2 s probSAT slice (X109 parameters) between v67 and CDCL in X1 w6order; paired with v7g on 302 W6 sources that reached X1 CDCL or timed out under v7 plus 30 controls',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def call(mod, cnf, truth, d, name):
    for p in Path(d).glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), str(truth), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=float(LIMIT) if to else None, stderr=None if to else pr.stderr[-300:])


def call_full(mod, cnf, truth, d, name):
    for p in Path(d).glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), str(truth), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    att = [(e['attempt'], e.get('result'), e.get('route_cpu')) for e in ev if 'attempt' in e]
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], attempts=att)
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=float(LIMIT) if to else None, attempts=att, stderr=None if to else pr.stderr[-300:])


def run(work, w6):
    import experiments.claude_u1_union as U
    import experiments.claude_x124_policy_v7g as X124
    for m in (MANIFEST, X124.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    w6src = {s_['id']: s_ for s_ in json.loads((Path(w6) / 'sources.json').read_text())}
    v7 = [json.loads(l) for l in open('experiments/results/x105-policy-v7/run.jsonl') if json.loads(l)['panel'] == 'w6']
    late = [r for r in v7 if r['x105']['result'] != 'certified' or r['x105']['route'] == 'cdcl']
    early = sorted(r['id'] for r in v7 if r['x105']['result'] == 'certified' and r['x105']['route'] in ('w8', 'v67'))
    ctrl = random.Random(116116).sample(early, 30)
    items = [dict(id=r['id'], set='late', truth=str(w6src[r['id']].get('truth')), name=(w6src[r['id']].get('aliases') or [{}])[0].get('name'),
                  v7=r['x105']['result'] if r['x105']['result'] != 'certified' else r['x105']['route']) for r in late]
    items += [dict(id=i_, set='control', truth=str(w6src[i_].get('truth')), name=(w6src[i_].get('aliases') or [{}])[0].get('name'), v7='early') for i_ in ctrl]

    def pair(t):
        i, it = t
        res = {}
        for a in (('v7h', 'v7g') if i % 2 == 0 else ('v7g', 'v7h')):
            mod = 'experiments.claude_x116_policy_v7h' if a == 'v7h' else 'experiments.claude_x124_policy_v7g'
            res[a] = call_full(mod, Path(w6) / 'src' / f"{it['id']}.cnf", it['truth'], work / 'certs', f"{it['id']}__{a}")
        return dict(it, sha256=w6src[it['id']]['sha256'], **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(items)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], name=row['name'], truth=row['truth'], v7h=(row['v7h']['result'], row['v7h']['route'], row['v7h']['cpu']),
                                  v7g=(row['v7g']['result'], row['v7g']['route'], row['v7g']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for part in ('late', 'control', 'all'):
        for tr in ('True', 'False', 'any'):
            g = [r for r in rows if (part == 'all' or r['set'] == part) and (tr == 'any' or r['truth'] == tr)]
            plus = sum(ok(r, 'v7h') and not ok(r, 'v7g') for r in g)
            minus = sum(ok(r, 'v7g') and not ok(r, 'v7h') for r in g)
            both = [r for r in g if ok(r, 'v7h') and ok(r, 'v7g')]
            s[f'{part}_{tr}'] = dict(n=len(g), v7h=sum(ok(r, 'v7h') for r in g), v7g=sum(ok(r, 'v7g') for r in g),
                                     v7h_only=[r['name'] or r['id'] for r in g if ok(r, 'v7h') and not ok(r, 'v7g')],
                                     v7g_only=[r['name'] or r['id'] for r in g if ok(r, 'v7g') and not ok(r, 'v7h')],
                                     sign_test_p=round(sum(comb(plus + minus, j) for j in range(min(plus, minus) + 1)) * 2 / 2 ** (plus + minus), 6) if plus + minus else None,
                                     cpu_v7h_minus_v7g_on_both=round(sum(r['v7h']['cpu'] - r['v7g']['cpu'] for r in both), 3), both=len(both),
                                     probsat_route=sum(r['v7h']['route'] == 'probsat' for r in g),
                                     wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('v7h', 'v7g')),
                                     rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in g for a in ('v7h', 'v7g')))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:4])
    else:
        worker(*sys.argv[2:6])
