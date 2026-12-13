"""Y6: which cost grows on renamed SAT witnesses (X88 hole-guided models under X104's renamings)?

X104: 385 / 410 renamed W24 / W6 SAT sources got checked hole-guided models; the 25 misses were every transform of
five n = 64 bases (wphp_sinz_sat_4_64, _5_64, wphp_totalizer_sat_5_64, wphp_bubble_sat_4_64,
wphp_commander_sat_4_64), and the cause was inferred (capacity probes per split class), not measured.
Inputs: those five bases and size-matched successes of the same families (k = 2, 3 at n = 64; k = 4, 5 at n = 32),
each untransformed and with X75's transform at seed 104104 (X104's first seed); plus a broken-equivalence near-miss
per base: one encoding clause of one hole (hole 5) dropped before the transform (still SAT; that hole is no longer
isomorphic to the others).
Arms, each one cold process with RLIMIT_CPU = 10 s for the whole arm, per-step CPU reported:
  x88      X88 as is: X60 holes, capacity by UP probe per canon_signed class, matching, completion, check
  iso      capacity probed on hole 0 only; every other hole gets hole 0's capacity only after its isomorphism to
           hole 0 is certified (X87 canonical form equal to hole 0's, early exit on the known form), else it is
           probed itself; the isomorphism CPU is reported separately (the cold cost of proving it)
  verify   capacity probed on hole 0; every other hole is checked to accept that capacity by one UP-consistency
           test (c literals true, the rest false), and probed itself only if the test fails
Steps: holes (X60), capacity, place (matching), complete (V89 with the hole literals fixed), check (verify_model).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y6_renamed_witness_cost W6DIR WORKDIR
  python3 -m experiments.claude_y6_renamed_witness_cost one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task Y6.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/y6-renamed-witness-cost')
BASES = ['wphp_sinz_sat_4_64', 'wphp_sinz_sat_5_64', 'wphp_totalizer_sat_5_64', 'wphp_bubble_sat_4_64', 'wphp_commander_sat_4_64',
         'wphp_sinz_sat_3_64', 'wphp_totalizer_sat_3_64', 'wphp_bubble_sat_3_64', 'wphp_commander_sat_3_64',
         'wphp_sinz_sat_2_64', 'wphp_totalizer_sat_4_32', 'wphp_sinz_sat_5_32', 'wphp_totalizer_sat_5_32']
ARMS = ('x88', 'iso', 'verify')


def worker(arm, cnf_path, outdir):
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x87_fast_canon as X87
    import experiments.claude_x88_counter_model as X88
    import verify_certificate as VC
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    fam, holes = X60.holes_of(cnf)
    say(step='holes', step_cpu=round(time.process_time() - t0, 3), holes=len(holes))
    t0 = time.process_time()
    iso_cpu, probes = 0.0, 0
    if arm == 'x88':
        by, cap = {}, []
        for x in holes:
            key = V4.canon_signed(x['lits'], x['local'])
            if key not in by:
                by[key] = X88.capacity(x['lits'], x['local'], VC)
                probes += 1
            cap.append(by[key])
        classes = len(by)
    else:
        c0 = X88.capacity(holes[0]['lits'], holes[0]['local'], VC)
        probes, cap, classes = 1, [c0], None
        if arm == 'iso':
            st, known = Counter(), set()
            t1 = time.process_time()
            o0 = X87.order_hole(holes[0]['lits'], holes[0]['local'], st, known)
            form0 = repr(V4.canon_signed(*o0))
            iso_cpu += time.process_time() - t1
        for x in holes[1:]:
            if arm == 'iso':
                t1 = time.process_time()
                o = X87.order_hole(x['lits'], x['local'], st, known)
                same = repr(V4.canon_signed(*o)) == form0
                iso_cpu += time.process_time() - t1
            else:
                units = [[l] for l in x['lits'][:c0]] + [[-l] for l in x['lits'][c0:]]
                same = not VC.RUP(VC.normalize([list(c) for c in x['local']] + units)).implied([])
            if same:
                cap.append(c0)
            else:
                cap.append(X88.capacity(x['lits'], x['local'], VC))
                probes += 1
    say(step='capacity', step_cpu=round(time.process_time() - t0, 3), probes=probes, classes=classes, iso_cpu=round(iso_cpu, 3),
        caps=sorted(Counter(cap).items()))
    t0 = time.process_time()
    got = X88.place([list(q) for q in fam], holes, cap) if holes and min(cap) >= 1 else None
    say(step='place', step_cpu=round(time.process_time() - t0, 3), placed=got is not None)
    if got is None:
        say(final='no placement')
        return
    t0 = time.process_time()
    chosen = {l for _, l in got}
    st_, model = V89.cdcl(cnf + [(l,) if l in chosen else (-l,) for x in holes for l in x['lits']], Counter())
    say(step='complete', step_cpu=round(time.process_time() - t0, 3), status=st_)
    if st_ != 'SAT':
        say(final='complete failed')
        return
    t0 = time.process_time()
    name = Path(cnf_path).stem + f'__{arm}'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.model.json'
    nv = max(abs(l) for c in cnf for l in c)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if model.get(v)))))
    ok, why = VM.verify(p)
    say(step='check', step_cpu=round(time.process_time() - t0, 3), verified=ok)
    say(final='model' if ok else 'rejected', reason=why)
    p.unlink()
    (Path(outdir) / f'{name}.cnf').unlink()


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_y6_renamed_witness_cost', 'one', arm, str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    steps = {e['step']: e for e in ev if 'step' in e}
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
                cpu=fin['cpu'] if fin else 10.0, last_step=ev[-1].get('step') if ev else None,
                **{f'{s}_cpu': steps.get(s, {}).get('step_cpu') for s in ('holes', 'capacity', 'place', 'complete', 'check')},
                probes=steps.get('capacity', {}).get('probes'), classes=steps.get('capacity', {}).get('classes'),
                iso_cpu=steps.get('capacity', {}).get('iso_cpu'), holes=steps.get('holes', {}).get('holes'))


def main(w6, work):
    import random
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x75_class_invariance as X75
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    src = {(s.get('aliases') or [{}])[0].get('name'): s for s in json.loads((Path(w6) / 'sources.json').read_text())}
    items = []
    for b in BASES:
        s = src[b]
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        _, holes = X60.holes_of(cnf)
        drop = tuple(sorted(holes[5]['local'][len(holes[5]['local']) // 2])) if len(holes) > 5 else None
        near = [c for c in cnf if tuple(sorted(c)) != drop] if drop else None
        for tag, c in (('base', cnf), ('t104104', X75.transform(cnf, 104104)), ('nearmiss_t104104', X75.transform(near, 104104) if near else None)):
            if c is None:
                continue
            text = W6.dimacs([list(x) for x in c]).encode()
            p = work / 'src' / f'{b}__{tag}.cnf'
            p.write_bytes(text)
            items.append(dict(base=b, presentation=tag, sha256=hashlib.sha256(text).hexdigest(), path=str(p),
                              dropped_clause=list(drop) if tag.startswith('near') else None))

    def one(it):
        return dict({k: v for k, v in it.items() if k != 'path'}, **{a: call(a, it['path'], work / 'out') for a in ARMS})
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(base=r['base'], pres=r['presentation'], **{a: (r[a]['result'], r[a]['cpu'], r[a]['capacity_cpu'], r[a]['probes'], r[a]['iso_cpu'])
                                                                          for a in ARMS})), flush=True)
    s = {a: dict(Counter(f"{r['presentation']}|{r[a]['result']}" for r in rows)) for a in ARMS}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
