"""X174: offline class-cache prefill as a sidecar between queries.

X168: v7k10's online seeding needs 3+ timed-out queries at n = 48 and never stores a class at n = 56 (S2 n = 48 neither).
Here, after every query that v7k10 does not certify and whose input is split, a sidecar process runs X168's seeded query
on that same input with the same cache directory and no query clock (CPU limit 900 s): X152's pipeline (ordering against
the cached forms, forms written), then for each missing class V89 CDCL, raw proof stored, X54 trim, trimmed proof stored
(X164's write-through cache), and the transported certificate verified by v4 (v6's RUP) into a scratch directory. The
query arm itself is v7k10 unchanged (X168's worker, 10 s). The sidecar's certificate is not counted as a certification
of that query (it is late); it is reported separately.
Stream: X168's frozen 44 queries (S1 / S2, k = 3, n = 48 / 56, base + 9 renamings, 4 W6), sequential, fresh cache.
Compared with X168's v7k10 rows (same panel, same machine, no sidecar).
Reported: certified per position and n; sidecar CPU and classes solved per call; CPU per class; break-even (the query
count after which every renaming of the group is certified, and the sidecar CPU spent until then).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x174_sidecar run X168PANEL
  python3 -m experiments.claude_x174_sidecar fill CNF CACHEDIR SCRATCHDIR   (sidecar process)
Written by Opus (Claude Opus 5.5) for todo.md task X174.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

OUT = Path('experiments/results/x174-sidecar')


def fill(cnf_path, cache_dir, scratch):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (900, 901))
    t0 = time.process_time()
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import verify_certificate_v6 as V6
    V1.check_rup = V6.check_rup
    import experiments.claude_x164_disk_cache_eager as X164
    import experiments.claude_x168_v7k10_seed as X168
    cd = Path(cache_dir)
    cd.mkdir(parents=True, exist_ok=True)
    pf = cd / 'pre_forms.json'
    pre = set(json.loads(pf.read_text())) if pf.exists() else set()
    classes = X164.WriteThrough(cd, pre)
    for p in cd.glob('class_*.json'):
        e = json.loads(p.read_text())
        classes.store(e['form'], e['entry'])
    Path(scratch).mkdir(parents=True, exist_ok=True)
    res, info = X168.seeded_query(cnf_path, dict(pre_forms=pre, classes=classes), scratch, cd)
    print(json.dumps(dict(result=res, cpu=round(time.process_time() - t0, 3), **info)), flush=True)


def run(panel):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_y2_policy_v7b as Y2
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    panel = Path(panel)
    items = json.loads((panel / 'sources.json').read_text())
    x168 = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x168-v7k10-seed/run.jsonl')}
    cache = panel / 'cache_x174'
    if cache.exists():
        shutil.rmtree(cache)
    os.environ['X158_CACHE'] = str(cache)
    certs = panel / 'certs_x174'
    certs.mkdir(exist_ok=True)
    rows = []
    for it in items:
        src = panel / 'src' / f"{it['id']}.cnf"
        r = V7J.call_full('experiments.claude_x168_v7k10_seed', src, 'None', certs, f"{it['id']}__x174")
        row = dict(it, sidecar_arm=r, x168_v7k10=x168[it['id']]['v7k10'], sidecar=None)
        if r['result'] != 'certified':
            cnf = [tuple(c) for c in VM.read_dimacs(src.read_bytes())]
            fam, holes = X60.holes_of(cnf)
            if holes and Y2.artificial_split(holes, V4):
                before = len(list(cache.glob('class_*.json')))
                t = time.time()
                pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x174_sidecar', 'fill', str(src), str(cache), str(panel / 'sidecar_x174')],
                                    capture_output=True, text=True)
                ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
                row['sidecar'] = dict(ev[-1] if ev else dict(result='error', stderr=pr.stderr[-300:]), wall=round(time.time() - t, 1),
                                      classes_added=len(list(cache.glob('class_*.json'))) - before)
        row['class_files'] = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
        rows.append(row)
        print(it['id'], json.dumps((r['result'], r['route'], r['cpu'], row['class_files'], row['sidecar'])), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r: r['sidecar_arm']['result'] == 'certified'
    ok0 = lambda r: r['x168_v7k10']['result'] == 'certified'
    mix = [r for r in rows if r['kind'] == 'mix']
    sc = [r['sidecar'] for r in rows if r['sidecar']]
    groups = {}
    for r in mix:
        groups.setdefault(r['id'].rsplit('_', 1)[0], []).append(r)
    be = {}
    for g, rs in groups.items():
        spent, first = 0.0, None
        for i, r in enumerate(rs):
            if all(ok(x) for x in rs[i:]) and first is None:
                first = r['position']
            if first is None and r['sidecar']:
                spent += r['sidecar'].get('cpu', 0)
        be[g] = dict(certified=sum(ok(x) for x in rs), x168_v7k10=sum(ok0(x) for x in rs), all_certified_from_position=first,
                     sidecar_cpu_until_then=round(spent, 1), sidecar_cpu_total=round(sum(x['sidecar'].get('cpu', 0) for x in rs if x['sidecar']), 1))
    solved = sum(s.get('misses', 0) for s in sc if s.get('result') in ('verified', 'rejected'))
    s = dict(n=len(rows), sidecar_arm=sum(ok(r) for r in rows), x168_v7k10=sum(ok0(r) for r in rows),
             only_sidecar_arm=[r['id'] for r in rows if ok(r) and not ok0(r)], only_x168_v7k10=[r['id'] for r in rows if ok0(r) and not ok(r)],
             rejected_or_error=sum(r['sidecar_arm']['result'] in ('rejected', 'error', 'wrong') for r in rows),
             by_n={n: dict(sidecar_arm=sum(ok(r) for r in mix if r['n'] == n), x168_v7k10=sum(ok0(r) for r in mix if r['n'] == n), of=20) for n in sorted({r['n'] for r in mix})},
             by_position={p: dict(sidecar_arm=sum(ok(r) for r in mix if r['position'] == p), x168_v7k10=sum(ok0(r) for r in mix if r['position'] == p)) for p in range(10)},
             w6=dict(sidecar_arm=sum(ok(r) for r in rows if r['kind'] == 'w6'), x168_v7k10=sum(ok0(r) for r in rows if r['kind'] == 'w6')),
             sidecar_calls=len(sc), sidecar_results={k: sum(x.get('result') == k for x in sc) for k in sorted({x.get('result') for x in sc})},
             sidecar_cpu_total=round(sum(x.get('cpu', 0) for x in sc), 1), sidecar_classes_solved=solved,
             sidecar_cpu_per_class=round(sum(x.get('cpu', 0) for x in sc if x.get('misses')) / max(1, solved), 1), groups=be,
             class_files_end=rows[-1]['class_files'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        fill(*sys.argv[2:5])
