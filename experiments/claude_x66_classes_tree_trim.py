"""X66: shape classes with per-class counter choice and core trimming (after X54 / X60).

Certificate: X60's classes (holes grouped by v4 canon_signed; one carrier
per class, signed refs within the class); per class the carrier proof is
the shorter of V89 CDCL with the verifier's sequential counter and with its
tree counter, then core-trimmed (X54's forward reason tracking + backward
reachability). Bound: lines = sum over classes of one trimmed hole proof.
Each source in a fresh process (RLIMIT_CPU = 120 s); certificate checked by
verifier/verify_certificate_v4.py on the source bytes. Reported: classes,
lines, build CPU, verify CPU, and the comparator's CPU (X55 build + verify
for its 24 shape certificates above 10 s; X67's open sources).
Inputs (bytes unchanged, from the prepared panels):
  x55   the 24 X55 shape certificates whose build + verify exceeded 10 s
        (W6 15, W24 9)
  x67   X67's 11 W94 / W114 sources the combined policy left open
        (3 w76_mixed, 2 adder_k3, 6 mto k = 3)

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x66_classes_tree_trim W6DIR W24DIR W94DIR W114DIR
Written by Opus (Claude Opus 5.5) for todo.md task X66.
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

OUT = Path('experiments/results/x66-classes-tree-trim')
LIMIT = 120


def construct(cnf):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x60_shape_classes as X60
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    fam, holes = X60.holes_of(cnf)
    m, n = len(fam), len(holes)
    if n < 2 or (m - 1) % n:
        return None, dict(stage='structure', m=m, n=n)
    k = (m - 1) // n
    cls = defaultdict(list)
    for i, h in enumerate(holes):
        cls[V4.canon_signed(h['lits'], h['local'])].append(i)
    out, lines, counters = [None] * n, 0, Counter()
    for members in cls.values():
        c0 = members[0]
        h0 = holes[c0]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        best = None
        for counter, build in (('sequential', V1.at_least), ('tree', V1.tree_at_least)):
            prob = [tuple(c) for c in V1.normalize(h0['local'] + build(list(h0['lits']), k + 1, top))]
            st, proof = V89.cdcl(prob, Counter())
            if st == 'UNSAT' and (best is None or len(proof) < len(best[2])):
                best = (counter, prob, proof)
        if best is None:
            return None, dict(stage='class_sat', m=m, n=n, k=k, classes=len(cls))
        counter, prob, proof = best
        proof = X54.trim(prob, [list(c) for c in proof])
        counters[counter] += 1
        lines += len(proof)
        out[c0] = dict(lits=h0['lits'], c=k, local=h0['local'], counter=counter, proof=proof)
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter=counter, ref=c0, signed=True)
    return dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out), \
        dict(m=m, n=n, k=k, classes=len(cls), counters=dict(counters), proof_lines=lines)


def worker(cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    cert, info = construct(cnf)
    out = dict(build_cpu=round(time.process_time() - t0, 2), **{('found_' + a if a in ('m', 'n', 'k') else a): v for a, v in info.items()})
    if cert is None:
        out['result'] = 'declined'
    else:
        name = Path(cnf_path).stem
        (Path(outdir) / f'{name}.cnf').write_bytes(raw)
        p = Path(outdir) / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        t1 = time.process_time()
        ok, why = V4.verify(p)
        out.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t1, 2))
    print(json.dumps(out), flush=True)


def main(w6dir, w24dir, w94dir, w114dir):
    OUT.mkdir(parents=True, exist_ok=True)
    x55 = [json.loads(l) for l in open('experiments/results/x55-shape-untouched/run.jsonl')]
    items = [('x55', dict(w6=w6dir, w24=w24dir)[r['panel']], r['panel'], r['id'], r['name'], round(r['build_cpu'] + r['verify_cpu'], 2))
             for r in x55 if r['result'] == 'verified' and r['build_cpu'] + r['verify_cpu'] > 10]
    x67 = [json.loads(l) for l in open('experiments/results/x67-combined-untouched/run.jsonl')]
    items += [('x67', dict(w94=w94dir, w114=w114dir)[r['panel']], r['panel'], r['id'], r['name'], None)
              for r in x67 if r['x59']['result'] != 'certified' and r['panel'] in ('w94', 'w114')]

    def one(t):
        src, d, panel, sid, name, before = t
        od = Path(d) / 'certs_x66'
        od.mkdir(exist_ok=True)
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x66_classes_tree_trim', 'one',
                             str(Path(d) / 'src' / f'{sid}.cnf'), str(od)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(src=src, panel=panel, id=sid, name=name, before_cpu=before)
        row.update(ev[-1] if ev else dict(result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-300:]))
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, items))
    tot = lambda r: r['build_cpu'] + r['verify_cpu'] if r['result'] == 'verified' else None
    s = dict(n=len(rows), by_src={src: dict(Counter(r['result'] for r in rows if r['src'] == src)) for src in ('x55', 'x67')},
             x55_now_within_10s=sum(1 for r in rows if r['src'] == 'x55' and tot(r) is not None and tot(r) <= 10),
             x67_newly_certified=[r['name'] for r in rows if r['src'] == 'x67' and r['result'] == 'verified'],
             x67_within_10s=sum(1 for r in rows if r['src'] == 'x67' and tot(r) is not None and tot(r) <= 10),
             speedup_x55_median=(lambda v: v[len(v) // 2] if v else None)(sorted(r['before_cpu'] / tot(r) for r in rows if r['src'] == 'x55' and tot(r))),
             rejected=sum(r['result'] == 'rejected' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:4])
    else:
        main(*sys.argv[1:5])
