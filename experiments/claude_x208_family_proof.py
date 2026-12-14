"""X208: class proofs from the family certificate instead of CDCL (v7jF), for renamed wphp and mixed PHP.

X206 / X210: on renamed wphp (n = 64 / 96) and mixed-encoding PHP (k = 3, n >= 26) the shape / tree routes are bounded by
the class proofs (X73.construct: per class, CDCL on the hole's local clauses plus a counter, then X54's trim; 1-10 s per
class), not by the ordering. For three encodings an explicit hole proof exists: X31 (order), W42 (sinz), W112 (adder),
reached through X46.certificate(enc, k, n) (capacity_hall; hole 0 carries 'proof' over local + counter, the others
reference it). Generating it costs <= 0.64 s at k = 2, n = 96.
family_class(h, k): for each enc in (order, sinz, adder) with m = len(h.lits) = k n + 1: the family's hole 0 (lits0,
  local0, counter, proof) from X46.certificate(enc, k, (m - 1) / k) (cached); if its local clause count equals h's, both
  holes are ordered canonically (X87.order_hole), the family hole's variables are offset (no clash) and X206.transport
  maps it onto h (pigeon position + clause matching + exact multiset check). On success the hole entry is
  lits = f(lits0) in the certificate's order, local = h.local, counter = the family's, and the proof lines mapped by f,
  with counter variables (above the family hole's top) shifted to the input hole's top (verifier v4 rebuilds the counter
  from lits, c and top); the class members' literal orders are permuted the same way (so v4's signed references hold).
  Otherwise the class falls back to X73's CDCL proof. Soundness: the certificate is checked by verifier v4.
construct_f(cnf, arm) = X73.construct with family_class tried per class first.
v7jF = X210's v7jm (X191 memoizations + per-class hole transport) with X73.construct = construct_f.
Measured: v7jF vs v7jm on X199's 72 wphp sources, X191's 24 fresh, and X210's 25 php_mix k = 3 (10 s CPU, X207's v8
replay), and per class: family proof used or CDCL.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x208_family_proof run X199WORK X191WORK X210WORK WORK
  python3 -m experiments.claude_x208_family_proof one CNF TRUTH OUTDIR NAME   (v7jF worker)
Written by Opus (Claude Opus 5.5) for todo.md task X208.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x208-family-proof')
STATS = Counter()
_FAM = {}
OFFSET = 10 ** 8


def family_hole(enc, k, m):
    key = (enc, k, m)
    if key not in _FAM:
        import experiments.claude_x46_shuffle_recovery as X46
        import experiments.claude_x103_target_cells as X87
        if (m - 1) % k:
            _FAM[key] = None
            return None
        cert = X46.certificate(enc, k, (m - 1) // k)
        h = cert['holes'][0]
        lits0, local0 = list(h['lits']), [list(c) for c in h['local']]
        top0 = max([abs(l) for c in local0 for l in c] + [abs(l) for l in lits0])
        _FAM[key] = dict(lits0=lits0, local0=local0, top0=top0, counter=h['counter'], proof=h['proof'], c=h['c'], canon=None)
    return _FAM[key]


def family_canon(F):
    import experiments.claude_x103_target_cells as X87
    if F['canon'] is None:                            # lazy: the adder hole's canonical order is expensive
        sh = lambda l: l + OFFSET if l > 0 else l - OFFSET
        cl, cc = X87.order_hole([sh(l) for l in F['lits0']], [[sh(l) for l in c] for c in F['local0']], Counter(), set())
        F['canon'] = (list(cl), [list(c) for c in cc])
    return F['canon']


def family_possible(holes, k):
    """Cheap pre-check: every hole has the size (pigeon literals, local clauses) of some family hole."""
    for h in holes:
        if not any((F := family_hole(enc, k, len(h['lits']))) is not None and len(F['local0']) == len(h['local']) and F['c'] == k
                   for enc in ('order', 'sinz', 'adder')):
            return False
    return True


def family_class(h, k):
    import experiments.claude_x103_target_cells as X87
    import experiments.claude_x206_hole_transport as X206
    m = len(h['lits'])
    hc = None
    for enc in ('order', 'sinz', 'adder'):
        F = family_hole(enc, k, m)
        if F is None or len(F['local0']) != len(h['local']) or F['c'] != k:
            continue
        if hc is None:
            a, b = X87.order_hole(h['lits'], h['local'], Counter(), set())
            hc = dict(lits=list(a), local=[list(c) for c in b])
        lits0c, local0c = family_canon(F)
        pig_of = {l: i for i, l in enumerate(lits0c)} | {l: i for i, l in enumerate(hc['lits'])}
        r = X206.transport(lits0c, local0c, hc, pig_of)
        if r is None:
            continue
        f = {}
        for a, b in zip(lits0c, r[0]):
            f[a], f[-a] = b, -b
        for c0, c1 in zip(local0c, r[1]):
            for a, b in zip(c0, c1):
                f[a], f[-a] = b, -b
        top = max([abs(l) for c in h['local'] for l in c] + [abs(l) for l in h['lits']])
        sh = lambda l: l + OFFSET if l > 0 else l - OFFSET

        def mp(l):
            v = abs(l)
            if v > F['top0']:
                return (v - F['top0'] + top) * (1 if l > 0 else -1)
            return f[sh(l)]
        try:
            lits = [mp(l) for l in F['lits0']]
            proof = [[mp(l) for l in ln] for ln in F['proof']]
        except KeyError:
            continue
        STATS[f'family_{enc}'] += 1
        return dict(lits=lits, counter=F['counter'], proof=proof)
    STATS['cdcl'] += 1
    return None


def construct_f(cnf, arm, allow_cdcl=True):
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x73_counter_choice as X73
    import verify_certificate_v4 as V4
    fam, holes = X60.holes_of(cnf)
    m, n = len(fam), len(holes)
    if n < 2 or (m - 1) % n:
        return None, dict(stage='structure')
    k = (m - 1) // n
    cls = defaultdict(list)
    for i, h in enumerate(holes):
        cls[V4.canon_signed(h['lits'], h['local'])].append(i)
    out, rest = [None] * n, []
    for members in cls.values():
        h0 = holes[members[0]]
        fc = family_class(h0, k)
        if fc is None:
            if not allow_cdcl:
                return None, dict(stage='no_family_proof')
            rest.append(members)
            continue
        pos = {l: j for j, l in enumerate(h0['lits'])}
        perm = [pos[l] for l in fc['lits']]
        out[members[0]] = dict(lits=fc['lits'], c=k, local=h0['local'], counter=fc['counter'], proof=fc['proof'])
        for i in members[1:]:
            out[i] = dict(lits=[holes[i]['lits'][j] for j in perm], c=k, local=holes[i]['local'], counter=fc['counter'], ref=members[0], signed=True)
    if rest:
        keep = {i for ms in rest for i in ms}
        sub = [holes[i] for i in sorted(keep)]
        idx = sorted(keep)
        base = X60.holes_of
        X60.holes_of = lambda c_: (fam, sub)
        try:
            r, info = X73_construct_orig(cnf, arm, n_total=n, k=k)
        finally:
            X60.holes_of = base
        if r is None:
            return None, info
        for j, hh in enumerate(r):
            if 'ref' in hh:
                hh = dict(hh, ref=idx[hh['ref']])
            out[idx[j]] = hh
    return dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out), dict(classes=len(cls), family=sum(1 for x in out if x and 'proof' in x) - 0)


def X73_construct_orig(cnf, arm, n_total, k):
    """X73.construct's per-class CDCL part on the remaining holes (X60.holes_of patched to them), with k fixed."""
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    fam, holes = X60.holes_of(cnf)
    cls = defaultdict(list)
    for i, h in enumerate(holes):
        cls[V4.canon_signed(h['lits'], h['local'])].append(i)
    out = [None] * len(holes)
    for members in cls.values():
        c0 = members[0]
        h0 = holes[c0]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        prob = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        r = V89.cdcl(prob, Counter())
        if r[0] != 'UNSAT':
            return None, dict(stage='class_sat')
        proof = X54.trim(prob, [list(c) for c in r[1]])
        out[c0] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=proof)
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=c0, signed=True)
    return out, {}


def install():
    import experiments.claude_x210_multi_transport as X210
    import experiments.claude_x73_counter_choice as X73
    X210.install()
    X73.construct = construct_f


def worker(cnf_path, truth, outdir, name):
    """v7jF: X210's install (X191 memoizations, per-class hole transport), X73.construct = construct_f, and a
    'family_shape' pre-route: if every hole class has a family proof (no CDCL), the capacity_hall certificate is built
    from the transported proofs in a 6 s slice and checked by v4; otherwise (or on failure) v7j's worker continues."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    install()
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x103_target_cells as X87
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    orig_read = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else orig_read(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()

    def attempt():
        if not W84.pigeon_family(cnf):
            return None
        fam, holes = X60.holes_of(cnf)
        if len(holes) < 2 or (len(fam) - 1) % len(holes) or not family_possible(holes, (len(fam) - 1) // len(holes)):
            return None
        X87.RULE[0] = 'first_largest'
        oh = [dict(zip(('lits', 'local'), X87.order_hole(x['lits'], x['local'], Counter(), set()))) for x in holes]
        base = X60.holes_of
        X60.holes_of = lambda c_: (fam, oh)
        try:
            return construct_f(cnf, 'tree', allow_cdcl=False)[0]
        finally:
            X60.holes_of = base
    try:
        cert = V93.run_slice(attempt, 6.0)
    except (V93.Slice, TimeoutError):
        cert = None
    except Exception as e:
        cert = None
        say(error=repr(e)[:150])
    if cert:
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
        ok, why = V4.verify(p)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='family_shape', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3), **{k: v for k, v in STATS.items()})
        if r in ('certified', 'wrong'):
            say(final=r, route='family_shape', answer=False, sha256=h)
            return
        for q in out.glob(f'{name}.*'):
            q.unlink()
    else:
        say(attempt='family_shape', result='none', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x125_policy_v7i as P
    P.worker(cnf_path, truth, outdir, name)



def run(w6, x199work, x191work, x210work, work):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_x60_shape_classes as X60
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for tag, wd, res, cond in (('x199', x199work, 'experiments/results/x199-wphp-stages/run.jsonl', lambda r: True),
                               ('x191', x191work, 'experiments/results/x191-tree-decline/run.jsonl', lambda r: r['id'].startswith('fresh')),
                               ('x210', x210work, 'experiments/results/x210-multi-transport/run.jsonl', lambda r: True)):
        for r in map(json.loads, open(res)):
            if cond(r):
                p = Path(wd) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(id=f"{tag}_{r['id']}", path=str(p), sat='_sat_' in r['id'] or r.get('sat') is True))
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    arms = {'v7jF': 'experiments.claude_x208_family_proof', 'v7jm': 'experiments.claude_x210_multi_transport'}

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7jF', 'v7jm') if i % 2 == 0 else ('v7jm', 'v7jF')):
            r = V7J.call_full(arms[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}__{a}")
            r['stages'] = r.pop('attempts')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    import experiments.claude_v93_cdcl_slice as V93
    gate = []                                          # the pre-route's decline path on all of W6, 3 s slice per source
    with (OUT / 'gate.jsonl').open('w') as gf:
        for s_ in json.loads((Path(w6) / 'sources.json').read_text()):
            cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s_['id']}.cnf").read_bytes())]
            t0 = time.process_time()

            def probe():
                if not W84.pigeon_family(cnf):
                    return False
                fam, holes = X60.holes_of(cnf)
                return len(holes) >= 2 and not (len(fam) - 1) % len(holes) and family_possible(holes, (len(fam) - 1) // len(holes))
            try:
                fire = V93.run_slice(probe, 3.0)
            except (V93.Slice, TimeoutError):
                fire = 'slice'
            except Exception:
                fire = False
            g = (round(time.process_time() - t0, 3), s_['aliases'][0]['name'], fire)
            gate.append(g)
            gf.write(json.dumps(g) + '\n')
            gf.flush()
    ok = lambda r, a: r[a]['result'] == 'certified'
    grp = lambda pre: [r for r in rows if r['id'].startswith(pre)]
    s = dict(gate=dict(w6_fired=[g[1] for g in gate if g[2] is True], slices=[g[1] for g in gate if g[2] == 'slice'], cpu_total=round(sum(g[0] for g in gate), 1), cpu_top=sorted(gate, key=lambda g: -g[0])[:10]),
             n=len(rows), by_set={pre: {a: sum(ok(r, a) for r in grp(pre)) for a in arms} | dict(n=len(grp(pre))) for pre in ('x199_', 'x191_', 'x210_')},
             v7jF_only=[r['id'] for r in rows if ok(r, 'v7jF') and not ok(r, 'v7jm')], v7jm_only=[r['id'] for r in rows if ok(r, 'v7jm') and not ok(r, 'v7jF')],
             family_shape=sum(r['v7jF']['route'] == 'family_shape' for r in rows if ok(r, 'v7jF')),
             wrong=sum(ok(r, a) and str(r[a].get('replay', '')).startswith('cert') == r['sat'] for r in rows for a in arms),
             replay_failures=[(r['id'], a) for r in rows for a in arms if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))

if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        run(*sys.argv[2:7])
