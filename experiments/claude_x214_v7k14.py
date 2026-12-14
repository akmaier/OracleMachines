"""X214: a cheap family-detection gate and v7k14 = v7k13h + the order / sinz family pre-route.

X213: the order / sinz family pre-route gains +6 -0 on renamed wphp / mixed PHP, but its detection cost > 1 s on 59 W6
sources (graph families g* / f2 / f3 / clean). Measured here: on those, W84.pigeon_family and X60.holes_of cost < 0.07 s;
the cost is the hole-size pre-check, which builds a family hole for the detected capacity k, and these formulas look like
2 holes of ~1,200 pigeons (k ~ 600). The wphp families have k <= 5.
Gate: W84.pigeon_family, X56.p0, X60.holes_of, k = (m - 1) / #holes <= 8 and m <= 4,000 pigeons, then X213's hole-size
pre-check (order / sinz), in a 1.0 s slice (0.3 s was too short: p0 + holes_of on the large wphp sources take
0.3-0.7 s).
v7k14's worker: X210's install (exact: X191 memoizations, per-class hole transport for X87.order_hole); the gate; if it
passes, X213's pre-route (X208.construct_f with order / sinz family proofs only, no CDCL, slice of 6 s minus the gate;
v4-checked); otherwise or on failure X212's v7k13h worker.
Runs: the gate on all 3,500 W6 sources (CPU, where it fires); freeze; v7k14 vs v7j on all of W6 with X201's harness
(experiments/claude_x214_w6.py), then X207's v8 replay on every stored artifact.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x214_v7k14 gate W6DIR
  python3 -m experiments.claude_x214_v7k14 freeze
  python3 -m experiments.claude_x214_v7k14 one CNF TRUTH OUTDIR NAME   (v7k14 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X214.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x214-v7k14')
PROTOCOL = OUT / 'protocol.json'
GATE = 1.0
PRE = 6.0
MAX_K, MAX_M = 8, 4000
FILES = ['experiments/claude_x214_v7k14.py', 'experiments/claude_x214_w6.py', 'experiments/claude_x213_family_pre.py', 'experiments/claude_x208_family_proof.py',
         'experiments/claude_x210_multi_transport.py', 'experiments/claude_x206_hole_transport.py', 'experiments/claude_x212_tight_gate.py',
         'experiments/claude_x209_v7k13.py', 'experiments/claude_x204_drop_pred.py', 'experiments/claude_x201_v7k12.py', 'experiments/claude_x207_replay_v8.py',
         'experiments/claude_x46_shuffle_recovery.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_certificate_v8.py', 'verifier/verify_model.py']


def detect(cnf):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x213_family_pre as X213
    fam = W84.pigeon_family(cnf)
    if not fam or not X56.p0(cnf)[0]:
        return None
    fam, holes = X60.holes_of(cnf)
    if len(holes) < 2 or (len(fam) - 1) % len(holes):
        return None
    k = (len(fam) - 1) // len(holes)
    if k > MAX_K or len(fam) > MAX_M:
        return None
    return (fam, holes, k) if X213.possible(holes, k, X213.PRE_ENCS) else None


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x210_multi_transport as X210
    X210.install()
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x103_target_cells as X87
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x213_family_pre as X213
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
    try:
        d = V93.run_slice(lambda: detect(cnf), GATE)
    except (V93.Slice, TimeoutError):
        d = None
    except Exception:
        d = None
    say(attempt='family_gate', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        fam, holes, k = d
        full = X208.family_class

        def attempt():
            X87.RULE[0] = 'first_largest'
            oh = [dict(zip(('lits', 'local'), X87.order_hole(x['lits'], x['local'], Counter(), set()))) for x in holes]
            base = X60.holes_of
            X60.holes_of = lambda c_: (fam, oh)

            def fc(hh, kk):
                saved = X208.family_hole
                X208.family_hole = lambda e, k_, m: saved(e, k_, m) if e in X213.PRE_ENCS else None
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
        try:
            cert = V93.run_slice(attempt, max(0.5, PRE - (time.process_time() - t0)))
        except (V93.Slice, TimeoutError):
            cert = None
        except Exception:
            cert = None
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
        else:
            say(attempt='family_shape', result='none', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x212_tight_gate as X212
    X212.worker(cnf_path, truth, outdir, name)


def gate_scan(w6):
    import experiments.claude_v93_cdcl_slice as V93
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        t0 = time.process_time()
        try:
            d = V93.run_slice(lambda: detect(cnf), GATE)
        except (V93.Slice, TimeoutError):
            d = None
        except Exception:
            d = None
        rows.append((round(time.process_time() - t0, 3), s['aliases'][0]['name'], bool(d)))
    (OUT / 'gate.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    import statistics
    s = dict(fired=[r[1] for r in rows if r[2]], cpu_total=round(sum(r[0] for r in rows), 1), cpu_max=max(r[0] for r in rows),
             median=statistics.median(r[0] for r in rows), over_0_1=sum(r[0] > 0.1 for r in rows), top=sorted(rows, key=lambda r: -r[0])[:8])
    (OUT / 'gate.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'fired'} | dict(n_fired=len(s['fired'])), indent=1))


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(dict(task='X214', candidate='v7k14 = X210 ordering hook + guarded order / sinz family pre-route (gate 1.0 s, k <= 8) + v7k13h (X212)',
                                        comparator='v7j', limit_cpu=10, files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(PROTOCOL.read_text())


if __name__ == '__main__':
    if sys.argv[1] == 'gate':
        gate_scan(sys.argv[2])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        worker(*sys.argv[2:6])
