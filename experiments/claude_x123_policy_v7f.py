"""X123: policy v7f = X115's v7e with X122's pigeon walk in the shape route, on fresh renamed mixes.

X122: after the canonical order, a nearest-neighbour walk over each class representative's pigeon literals (the same
position permutation for every member of the class) brings renamed mixed k = 3 shape-route proofs within 1.0-1.3x of
source order. v7f = v7e with that walk applied in the shape route when the canonical order ran (the '+canon' branch);
the tree slice, construct, gates, caps and slice lengths are v7e's code, copied. Frozen in x123-policy-v7f/manifest.json
before any input was generated.
Fresh set: X75's transform at seeds 123123 + i, i < 2 (not used before): G1 sinz/adder, G2 order/commander/totalizer,
G3 bubble/sinz/commander, and adder / totalizer controls; k = 2, 3; n = 16, 24, 32, 48; UNSAT. Plus X107's 28-input
residual. Paired cold against v7e; every attempt's route CPU is logged so misses can be attributed to a stage.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x123_policy_v7f freeze
  python3 -m experiments.claude_x123_policy_v7f run WORKDIR X107PANEL
  python3 -m experiments.claude_x123_policy_v7f one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X123 (derived from X115).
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

OUT = Path('experiments/results/x123-policy-v7f')
SHAPE_CANON_MAX_LOCAL = 2200                            # X105: ordering <= 1.4 s up to 1,135 local clauses on X102's mixes
CANON_MAX_LOCAL = 2200                                  # X96: ordering <= 1.1 s up to 1,034 local clauses, 3.2-4.7 s at 1,295
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
FILES = ['experiments/claude_x123_policy_v7f.py', 'experiments/claude_x122_canon_renumber.py', 'experiments/claude_x118_mixed_frontier.py', 'experiments/claude_x115_policy_v7e.py', 'experiments/claude_x103_target_cells.py', 'experiments/claude_x113_policy_v7d.py', 'experiments/claude_x108_incremental_canon.py', 'experiments/claude_y2_policy_v7b.py', 'experiments/claude_x105_policy_v7.py', 'experiments/claude_x99_policy_v6.py', 'experiments/claude_x93_policy_v5.py', 'experiments/claude_x98_batch_recovery.py', 'experiments/claude_x87_fast_canon.py', 'experiments/claude_x86_policy_v4.py', 'experiments/claude_x90_binary_fallback.py', 'experiments/claude_x85_policy_v3.py', 'experiments/claude_w116_tree_recognition.py',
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
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, policy='v7f: v7e with X122 pigeon walk per class in the shape route (+canon branch); paired with v7e on fresh renamed G1-G3 / adder / totalizer (seeds 123123-123124) and the X107 residual',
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


def run(work, x107):
    import experiments.claude_u1_union as U
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x115_policy_v7e as X115
    for m in (MANIFEST, X115.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    per = lambda fs: (lambda n: [fs[j % len(fs)] for j in range(n)])
    fams = {'G1': per(('sinz', 'adder')), 'G2': per(('order', 'commander', 'totalizer')), 'G3': per(('bubble', 'sinz', 'commander')),
            'adder': per(('adder',)), 'totalizer': per(('totalizer',))}
    items = []
    for fam, f in fams.items():
        for k in (2, 3):
            for n in (16, 24, 32, 48):
                cnf = X58.php(k, n, f(n))
                for i in range(2):
                    text = W6.dimacs([list(c) for c in X75.transform(cnf, 123123 + i)]).encode()
                    sid = f'{fam}_k{k}_n{n}_t{i}'
                    p = work / 'src' / f'{sid}.cnf'
                    p.write_bytes(text)
                    items.append(dict(id=sid, set='fresh', family=fam, k=k, n=n, truth=False, path=str(p), sha256=hashlib.sha256(text).hexdigest()))
    x107 = Path(x107)
    res107 = json.loads(Path('experiments/results/x107-second-holdout/run.json').read_text())['summary']['residual']
    src107 = {s_['id']: s_ for s_ in json.loads((x107 / 'sources.json').read_text())}
    for sid in res107:
        p = x107 / 'src' / f'{sid}.cnf'
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h == src107[sid]['sha256'], sid
        items.append(dict(id=sid, set='x107_residual', family=sid.split('_')[0], k=int(sid.split('_')[1][1:]), n=int(sid.split('_')[2][1:]), truth=False, path=str(p), sha256=h))

    def pair(t):
        i, it = t
        res = {}
        for a in (('v7f', 'v7e') if i % 2 == 0 else ('v7e', 'v7f')):
            mod = 'experiments.claude_x123_policy_v7f' if a == 'v7f' else 'experiments.claude_x115_policy_v7e'
            res[a] = call_full(mod, it['path'], 'False', work / 'certs', f"{it['id']}__{a}")
        return dict({k: v for k, v in it.items() if k != 'path'}, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(items)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], v7f=(row['v7f']['result'], row['v7f']['route'], row['v7f']['cpu']), v7e=(row['v7e']['result'], row['v7e']['route'], row['v7e']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = {}
    for part in ('fresh', 'x107_residual', 'all'):
        g = [r for r in rows if part == 'all' or r['set'] == part]
        plus = sum(ok(r, 'v7f') and not ok(r, 'v7e') for r in g)
        minus = sum(ok(r, 'v7e') and not ok(r, 'v7f') for r in g)
        s[part] = dict(n=len(g), v7f=sum(ok(r, 'v7f') for r in g), v7e=sum(ok(r, 'v7e') for r in g), v7f_only=plus, v7e_only=minus,
                       sign_test_p=round(sum(comb(plus + minus, j) for j in range(min(plus, minus) + 1)) * 2 / 2 ** (plus + minus), 4) if plus + minus else None,
                       wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('v7f', 'v7e')),
                       rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in g for a in ('v7f', 'v7e')),
                       by_kn={f'{fam}_k{k}_n{n}': [sum(ok(r, 'v7f') for r in g if (r['family'], r['k'], r['n']) == (fam, k, n)),
                                                   sum(ok(r, 'v7e') for r in g if (r['family'], r['k'], r['n']) == (fam, k, n)),
                                                   sum((r['family'], r['k'], r['n']) == (fam, k, n) for r in g)]
                              for fam, k, n in sorted({(r['family'], r['k'], r['n']) for r in g})})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({p: {k: v for k, v in s[p].items() if k != 'by_kn'} for p in s}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:4])
    else:
        worker(*sys.argv[2:6])
