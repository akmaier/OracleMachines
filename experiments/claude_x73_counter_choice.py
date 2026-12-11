"""X73: choose the counter without building both (growing-family bound, after X66).

X66 builds, per shape class, V89 CDCL proofs with both the sequential and
the tree counter and keeps the shorter (then trims). Its build CPU is
dominated by the two CDCL runs. Arms here, per class, each followed by X54's
trimming and checked by verify_certificate_v4.py:
  both     X66 as is (reference)
  tree     only the tree counter (X66: tree won 22 / 24 X55 cases)
  probe    run both counters for PROBE = 0.5 s CPU each (V93 slices); if
           exactly one finishes, keep it; if both finish, keep the shorter;
           if neither, build the tree counter to completion
Inputs: X66's 35 sources (bytes unchanged), each in a fresh process per arm
with RLIMIT_CPU = 120 s. Reported: build CPU, lines, verify CPU, and for
'tree' / 'probe' the line ratio to 'both'.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x73_counter_choice W6DIR W24DIR W94DIR W114DIR
Written by Opus (Claude Opus 5.5) for todo.md task X73.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x73-counter-choice')
PROBE = 0.5


def construct(cnf, arm):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    fam, holes = X60.holes_of(cnf)
    m, n = len(fam), len(holes)
    if n < 2 or (m - 1) % n:
        return None, dict(stage='structure')
    k = (m - 1) // n
    cls = defaultdict(list)
    for i, h in enumerate(holes):
        cls[V4.canon_signed(h['lits'], h['local'])].append(i)
    out, lines, chosen = [None] * n, 0, Counter()
    for members in cls.values():
        c0 = members[0]
        h0 = holes[c0]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        probs = {name: [tuple(c) for c in V1.normalize(h0['local'] + b(list(h0['lits']), k + 1, top))]
                 for name, b in (('sequential', V1.at_least), ('tree', V1.tree_at_least))}
        runs = {}
        if arm == 'both':
            runs = {name: V89.cdcl(p, Counter()) for name, p in probs.items()}
        elif arm == 'tree':
            runs = {'tree': V89.cdcl(probs['tree'], Counter())}
        else:
            for name, p in probs.items():
                try:
                    r = V93.run_slice(lambda p=p: V89.cdcl(p, Counter()), PROBE)
                except (V93.Slice, TimeoutError):
                    r = None
                if r is not None:
                    runs[name] = r
            if not runs:
                runs = {'tree': V89.cdcl(probs['tree'], Counter())}
        good = {name: r[1] for name, r in runs.items() if r[0] == 'UNSAT'}
        if not good:
            return None, dict(stage='class_sat')
        counter = min(good, key=lambda name: len(good[name]))
        proof = X54.trim(probs[counter], [list(c) for c in good[counter]])
        chosen[counter] += 1
        lines += len(proof)
        out[c0] = dict(lits=h0['lits'], c=k, local=h0['local'], counter=counter, proof=proof)
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter=counter, ref=c0, signed=True)
    return dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out), dict(classes=len(cls), chosen=dict(chosen), proof_lines=lines)


def worker(arm, cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (120, 121))
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    cert, info = construct(cnf, arm)
    out = dict(arm=arm, build_cpu=round(time.process_time() - t0, 2), **info)
    if cert is None:
        out['result'] = 'declined'
    else:
        name = Path(cnf_path).stem + '__' + arm
        (Path(outdir) / f'{name}.cnf').write_bytes(raw)
        p = Path(outdir) / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        t1 = time.process_time()
        ok, why = V4.verify(p)
        out.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t1, 2))
    print(json.dumps(out), flush=True)


def main(*dirs):
    OUT.mkdir(parents=True, exist_ok=True)
    pd = dict(zip(('w6', 'w24', 'w94', 'w114'), dirs))
    x66 = json.load(open('experiments/results/x66-classes-tree-trim/run.json'))['rows']

    def one(t):
        r, arm = t
        d = Path(pd[r['panel']])
        od = d / 'certs_x73'
        od.mkdir(exist_ok=True)
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x73_counter_choice', 'one', arm,
                             str(d / 'src' / f'{r["id"]}.cnf'), str(od)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        res = ev[-1] if ev else dict(arm=arm, result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-200:])
        return dict(id=r['id'], panel=r['panel'], name=r['name'], **res)
    jobs = [(r, arm) for r in x66 for arm in ('both', 'tree', 'probe')]
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(one, jobs))
    rows = defaultdict(dict)
    for x in res:
        rows[(x['panel'], x['id'], x['name'])][x['arm']] = {k: v for k, v in x.items() if k not in ('id', 'panel', 'name', 'arm')}
    rows = [dict(panel=k[0], id=k[1], name=k[2], **v) for k, v in rows.items()]
    for r in rows:
        print(json.dumps(dict(name=r['name'], **{a: (r[a].get('result'), r[a].get('build_cpu'), r[a].get('proof_lines'), r[a].get('chosen'))
                                                  for a in ('both', 'tree', 'probe')})), flush=True)
    ok = lambda r, a: r[a].get('result') == 'verified'
    med = lambda v: sorted(v)[len(v) // 2] if v else None
    s = dict(n=len(rows), verified={a: sum(ok(r, a) for r in rows) for a in ('both', 'tree', 'probe')},
             rejected=sum(r[a].get('result') == 'rejected' for r in rows for a in ('both', 'tree', 'probe')),
             build_cpu_ratio_vs_both={a: med([r[a]['build_cpu'] / r['both']['build_cpu'] for r in rows if ok(r, a) and ok(r, 'both')])
                                      for a in ('tree', 'probe')},
             lines_ratio_vs_both={a: med([r[a]['proof_lines'] / r['both']['proof_lines'] for r in rows if ok(r, a) and ok(r, 'both')])
                                  for a in ('tree', 'probe')},
             lines_worse_than_both={a: sum(1 for r in rows if ok(r, a) and ok(r, 'both') and r[a]['proof_lines'] > 1.1 * r['both']['proof_lines'])
                                    for a in ('tree', 'probe')},
             within_10s={a: sum(1 for r in rows if ok(r, a) and r[a]['build_cpu'] + r[a]['verify_cpu'] <= 10) for a in ('both', 'tree', 'probe')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(*sys.argv[1:5])
