"""X88: hole-guided models for W24's SAT totalizer siblings (SAT witness, after W116).

W116 declines W24's 18 SAT totalizer sources at its structure step (no
UNSAT capacity count). v3 / v4 certify them by pair-first (0.6-2.9 s, X85 /
X86). Here, a generator-free witness that uses the holes directly:
  1. holes      X60's holes_of (pigeon family, each hole's literals and local
                clauses)
  2. capacity   per hole shape class (v4 canon_signed), the largest c such
                that setting c of the hole's literals true and the rest false
                leaves the hole's local clauses UP-consistent (a totalizer is
                UP-complete for its bound, so this finds k; checked by step 5)
  3. placement  capacitated bipartite matching of pigeons to holes (augmenting
                paths), each pigeon through one of its own literals
  4. complete   all hole literals fixed (placed true, others false); V89's CDCL
                on the source plus these units (unit propagation settles the
                totalizer registers; any residual is searched)
  5. check      oracle-model-1, verify_model.py on the source bytes
No placement (too many pigeons for the capacities) ends with 'no placement';
the 18 UNSAT siblings are the negative control. The same worker also runs on
all other W24 sources (untouched families; summary kept separate).
Cold process, RLIMIT_CPU = 10 s; comparator v3's route and CPU (X85).

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x88_counter_model W24DIR
  python3 -m experiments.claude_x88_counter_model one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X88.
"""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x88-counter-model')


def capacity(lits, local, VC):
    def ok(c):
        units = [[l] for l in lits[:c]] + [[-l] for l in lits[c:]]
        return not VC.RUP(VC.normalize([list(x) for x in local] + units)).implied([])
    lo, hi = 0, len(lits)                                 # monotone: the largest c with ok(c)
    if not ok(0):
        return -1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ok(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo


def place(pigeons, holes, cap):
    where = {l: j for j, h in enumerate(holes) for l in h['lits']}
    opts = [[(where[l], l) for l in p if l in where] for p in pigeons]
    load = [[] for _ in holes]
    got = [None] * len(pigeons)

    def aug(i, seen):
        for j, l in opts[i]:
            if j in seen:
                continue
            seen.add(j)
            if len(load[j]) < cap[j]:
                load[j].append(i)
                got[i] = (j, l)
                return True
            for i2 in list(load[j]):
                if aug(i2, seen):
                    load[j].remove(i2)
                    load[j].append(i)
                    got[i] = (j, l)
                    return True
        return False
    for i in range(len(pigeons)):
        if not aug(i, set()):
            return None
    return got


def worker(cnf_path, outdir):
    import hashlib
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate as VC
    import verify_certificate_v4 as V4
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    fam, holes = X60.holes_of(cnf)
    say(step='holes', step_cpu=round(time.process_time() - t0, 3), pigeons=len(fam), holes=len(holes))
    if not holes:
        say(final='declined', stage='holes')
        return
    t0 = time.process_time()
    by = {}
    cap = []
    for h in holes:
        key = V4.canon_signed(h['lits'], h['local'])
        if key not in by:
            by[key] = capacity(h['lits'], h['local'], VC)
        cap.append(by[key])
    say(step='capacity', step_cpu=round(time.process_time() - t0, 3), classes=len(by), caps=sorted(Counter(cap).items()))
    t0 = time.process_time()
    got = place([list(p) for p in fam], holes, cap)
    say(step='place', step_cpu=round(time.process_time() - t0, 3), placed=got is not None)
    if got is None:
        say(final='no placement', total_capacity=sum(c for c in cap if c > 0), pigeons=len(fam))
        return
    t0 = time.process_time()
    chosen = {l for _, l in got}
    units = [(l,) if l in chosen else (-l,) for h in holes for l in h['lits']]
    st, model = V89.cdcl(cnf + units, Counter())
    say(step='complete', step_cpu=round(time.process_time() - t0, 3), status=st)
    if st != 'SAT':
        say(final='complete failed', status=st)
        return
    name = Path(cnf_path).stem + '__x88'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p = Path(outdir) / f'{name}.model.json'
    nv = max(abs(l) for c in cnf for l in c)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v in range(1, nv + 1) if model.get(v)))))
    ok, why = VM.verify(p)
    say(final='model' if ok else 'rejected', reason=why)
    p.unlink()
    (Path(outdir) / f'{name}.cnf').unlink()


def call(cnf_path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x88_counter_model', 'one', str(cnf_path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    steps = {e['step']: e for e in ev if 'step' in e}
    res = dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               cpu=fin['cpu'] if fin else 10.0, caps=steps.get('capacity', {}).get('caps'), classes=steps.get('capacity', {}).get('classes'),
               **{f'{s}_cpu': steps.get(s, {}).get('step_cpu') for s in ('holes', 'capacity', 'place', 'complete')})
    if res['result'] == 'error':
        res['stderr'] = pr.stderr[-300:]
    return res


def main(w24):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(w24) / 'certs_x88'
    d.mkdir(exist_ok=True)
    x85 = {r['id']: r['x85'] for r in map(json.loads, open('experiments/results/x85-policy-v3/run.jsonl')) if r['panel'] == 'w24'}
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for s in json.loads((Path(w24) / 'sources.json').read_text()):
            name = s['aliases'][0].get('name', '')
            r = dict(id=s['id'], name=name, group=s['aliases'][0].get('group'), totalizer='totalizer' in name, truth=s.get('truth'), sha256=s['sha256'],
                     x88=call(Path(w24) / 'src' / f"{s['id']}.cnf", d), x85={a: x85[s['id']][a] for a in ('result', 'route', 'cpu')})
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(name=name, truth=r['truth'], x88=(r['x88']['result'], r['x88']['cpu']), x85=(r['x85']['route'], r['x85']['cpu']))), flush=True)
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    s = dict(totalizer=summary([r for r in rows if r['totalizer']], med), all_w24=summary(rows, med),
             wrong=sum(r['x88']['result'] == 'model' and r['truth'] is False for r in rows),
             all_w24_models_x85_not_certified=[r['name'] for r in rows if r['x88']['result'] == 'model' and r['x85']['result'] != 'certified'],
             all_w24_models_by_group=dict(Counter(r['group'] for r in rows if r['x88']['result'] == 'model')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


def summary(rows, med):
    sat = [r for r in rows if r['truth'] is True]
    uns = [r for r in rows if r['truth'] is False]
    return dict(sat=len(sat), models=sum(r['x88']['result'] == 'model' for r in sat), rejected=sum(r['x88']['result'] == 'rejected' for r in rows),
             sat_cpu_median=med([r['x88']['cpu'] for r in sat]), x85_sat_cpu_median=med([r['x85']['cpu'] for r in sat]),
             faster_than_x85=sum(r['x88']['result'] == 'model' and r['x88']['cpu'] < r['x85']['cpu'] for r in sat),
             unsat=len(uns), unsat_models=sum(r['x88']['result'] == 'model' for r in uns),
             unsat_results=dict(Counter(r['x88']['result'] for r in uns)), sat_results=dict(Counter(r['x88']['result'] for r in sat)))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
