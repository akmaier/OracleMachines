"""X213: the family_shape pre-route restricted to order / sinz, with a detection budget (v7jF2).

X208: transported family proofs gain +8 on renamed wphp / mixed PHP, but the pre-route lost the two plain adder wphp
sources (the adder family hole's canonical ordering ate the 6 s slice) and its detection (W84.pigeon_family, X60.holes_of,
size pre-check) reached the 3 s cap on 7 non-pigeon W6 sources.
v7jF2's worker (X208's otherwise):
  detection   pigeon family, holes and the size pre-check restricted to order / sinz family holes, in a 1.2 s slice (0.5 s
              was too short: generating the order family hole at n = 96 alone costs ~0.3 s)
  pre-route   if detection passes: hole ordering (X210's per-class transport) and X208.construct_f with family proofs
              from order / sinz only and no CDCL, in a slice of 6 s minus the detection time; certificate checked by v4
  otherwise   v7j's worker with X208's install (X73.construct = construct_f with all three families incl. adder, CDCL
              fallback)
Measured as X208: v7jF2 vs v7jm (X210) on X208's 121 sources (X199's 72, X191's 24 fresh, X210's 25 php_mix), 10 s CPU,
X207's v8 replay; and the pre-route's detection on all 3,500 W6 sources.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x213_family_pre run W6DIR X199WORK X191WORK X210WORK WORK
  python3 -m experiments.claude_x213_family_pre one CNF TRUTH OUTDIR NAME   (v7jF2 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X213.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x213-family-pre')
PRE_ENCS = ('order', 'sinz')
DETECT = 1.2
PRE = 6.0


_SIZE = {}


def hole_size(enc, k, m):
    """Local clause count of one hole of the plain family encoding over m inputs with capacity k (cached; built with the
    generators' encoding functions only, no certificate)."""
    key = (enc, k, m)
    if key not in _SIZE:
        import experiments.claude_v62_encoded_capacity as V62
        import experiments.claude_v72_heldout_encodings as V72
        enc_fn = V72.ENC.get(enc) or V62.ENC.get(enc)
        fresh = V62.Fresh(m)
        _SIZE[key] = len([c for c in enc_fn(list(range(1, m + 1)), k, fresh) if c]) if enc_fn else None
    return _SIZE[key]


def possible(holes, k, encs):
    for h in holes:
        if not any(hole_size(e, k, len(h['lits'])) == len(h['local']) for e in encs):
            return False
    return True


def detect(cnf):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x60_shape_classes as X60
    if not W84.pigeon_family(cnf):
        return None
    fam, holes = X60.holes_of(cnf)
    if len(holes) < 2 or (len(fam) - 1) % len(holes):
        return None
    k = (len(fam) - 1) // len(holes)
    return (fam, holes, k) if possible(holes, k, PRE_ENCS) else None


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x208_family_proof as X208
    X208.install()
    import experiments.claude_v93_cdcl_slice as V93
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
    import experiments.claude_w84_pigeon_orientation as W84
    for mod, fn in ((X60, 'holes_of'), (W84, 'pigeon_family')):  # content-keyed memo: v7j's routes build their own cnf lists
        inner = getattr(mod, fn)
        memo = []

        def wrapped(c, inner=inner, memo=memo):
            for key, val in memo:
                if key is c or (len(key) == len(c) and key == c):
                    return val
            val = inner(c)
            memo.append((c, val))
            return val
        setattr(mod, fn, wrapped)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    try:
        d = V93.run_slice(lambda: detect(cnf), DETECT)
    except (V93.Slice, TimeoutError):
        d = None
    except Exception:
        d = None
    say(attempt='family_detect', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    cert = None
    if d:
        fam, holes, k = d
        full = X208.family_class

        def attempt():
            X87.RULE[0] = 'first_largest'
            oh = [dict(zip(('lits', 'local'), X87.order_hole(x['lits'], x['local'], Counter(), set()))) for x in holes]
            base = X60.holes_of
            X60.holes_of = lambda c_: (fam, oh)

            def fc(hh, kk):                            # family proofs from order / sinz only
                saved = X208.family_hole
                X208.family_hole = lambda e, k_, m: saved(e, k_, m) if e in PRE_ENCS else None
                try:
                    return full(hh, kk)
                finally:
                    X208.family_hole = saved
            X208.family_class = fc
            try:
                return X208.construct_f(cnf, 'tree', allow_cdcl=False)[0]
            finally:
                X60.holes_of = base
                X208.family_class = full
        t1 = time.process_time()
        try:
            cert = V93.run_slice(attempt, max(0.5, PRE - (t1 - t0)))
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
        say(attempt='family_shape', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='family_shape', answer=False, sha256=h)
            return
        for q in out.glob(f'{name}.*'):
            q.unlink()
    elif d:
        say(attempt='family_shape', result='none', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x125_policy_v7i as P
    P.worker(cnf_path, truth, outdir, name)


def run(w6, x199work, x191work, x210work, work):
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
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
    arms = {'v7jF2': 'experiments.claude_x213_family_pre', 'v7jm': 'experiments.claude_x210_multi_transport'}

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7jF2', 'v7jm') if i % 2 == 0 else ('v7jm', 'v7jF2')):
            r = V7J.call_full(arms[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}__{a}")
            r['stages'] = r.pop('attempts')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    gate = []
    with (OUT / 'gate.jsonl').open('w') as gf:
        for s_ in json.loads((Path(w6) / 'sources.json').read_text()):
            cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s_['id']}.cnf").read_bytes())]
            t0 = time.process_time()
            try:
                d = V93.run_slice(lambda: detect(cnf), DETECT)
            except (V93.Slice, TimeoutError):
                d = None
            except Exception:
                d = None
            g = (round(time.process_time() - t0, 3), s_['aliases'][0]['name'], bool(d))
            gate.append(g)
            gf.write(json.dumps(g) + '\n')
    ok = lambda r, a: r[a]['result'] == 'certified'
    grp = lambda pre: [r for r in rows if r['id'].startswith(pre)]
    s = dict(gate=dict(w6_fired=[g[1] for g in gate if g[2]], cpu_total=round(sum(g[0] for g in gate), 1), cpu_max=max(g[0] for g in gate),
                       cpu_top=sorted(gate, key=lambda g: -g[0])[:8]),
             n=len(rows), by_set={pre: {a: sum(ok(r, a) for r in grp(pre)) for a in arms} | dict(n=len(grp(pre))) for pre in ('x199_', 'x191_', 'x210_')},
             v7jF2_only=[r['id'] for r in rows if ok(r, 'v7jF2') and not ok(r, 'v7jm')], v7jm_only=[r['id'] for r in rows if ok(r, 'v7jm') and not ok(r, 'v7jF2')],
             family_shape=sum(r['v7jF2']['route'] == 'family_shape' for r in rows if ok(r, 'v7jF2')),
             wrong=sum(ok(r, a) and str(r[a].get('replay', '')).startswith('cert') == r['sat'] for r in rows for a in arms),
             replay_failures=[(r['id'], a) for r in rows for a in arms if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:7])
    else:
        worker(*sys.argv[2:6])
