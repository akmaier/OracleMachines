"""W106: cold protocol v3, frozen and rerun whole.

Today's cold gains (W100, W101, W103) are unions over separate runs. Here
one protocol is frozen (w106-cold-v3/manifest.json, committed before the
run) and run once on W6's 3,500 and W24's 380 sources. Every attempt is a
fresh process under RLIMIT_CPU = 10 s, and the first certified attempt
wins. The order:
  1. w8b             W31's worker
  2. v85             W31's worker
  3. plain           W98's worker, --only=plain  (W103: capacity on the unoriented CNF)
  4. w52             W98's worker, --only=w52    (W52-oriented capacity, un-flipped)
  5. pigeon          W98's worker, --only=pigeon (W84 / W99 pigeon-first orientation)
  6. cdcl            W31's worker
Proof sharing is on (W98's dedupe). Every certificate or model is checked
by the standalone verifier on the original bytes inside its attempt.
Comparators: W31's cold run, and the union of W31, W100 (W24 renamings,
W52- and pigeon-first), W101 (W6) and W103 (capacity first).
Because of W74 / X1, every attempt also records its CPU.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_w106_cold_v3 freeze
  python3 -m experiments.claude_w106_cold_v3 run W6DIR W24DIR [JOBS]
Written by Opus (Claude Opus 5.5) for todo.md task W106.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/w106-cold-v3')
MANIFEST = OUT / 'manifest.json'
ORDER = ('w8b', 'v85', 'plain', 'w52', 'pigeon', 'cdcl')
FILES = ['experiments/claude_w106_cold_v3.py', 'experiments/claude_w31_v85_cold_union.py', 'experiments/claude_w98_unflip.py',
         'experiments/claude_w6_cold_union.py', 'experiments/claude_v85_freeze.py', 'experiments/claude_w8b_blind_modular.py',
         'experiments/claude_v89_fast_cdcl.py', 'experiments/claude_v74_single_clause_holes.py', 'experiments/claude_v81_fast_capacity.py',
         'experiments/claude_w83_oriented_diagnosis.py', 'experiments/claude_w84_pigeon_orientation.py',
         'verifier/verify_certificate.py', 'verifier/verify_model.py']


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(order=ORDER, limit_cpu_seconds=10, files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def unflip_attempt(wd, src, only):
    d = Path(wd) / 'certs_w106'
    d.mkdir(exist_ok=True)
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w98_unflip', 'one',
                         str(Path(wd) / 'src' / f'{src["id"]}.cnf'), str(d), f'{src["id"]}__{only}', f'--only={only}'],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    res = next((e for e in ev if 'result' in e), None)
    st = [e for e in ev if 'stage' in e]
    row = dict(route=only, wall=round(time.time() - t0, 2), returncode=pr.returncode)
    if res is None:
        row.update(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', stage=st[-1]['stage'] if st else 'start',
                   cpu=10.0, stderr=None if pr.returncode in (-24, -9) else pr.stderr[-300:])
    else:
        row.update(result=res['result'], cpu=res.get('cpu'), reason=res.get('reason'))
    return row


def one(panel, wd, src):
    import experiments.claude_w31_v85_cold_union as W31
    atts = []
    for route in ORDER:
        a = unflip_attempt(wd, src, route) if route in ('plain', 'w52', 'pigeon') else W31.attempt(wd, src, route)
        atts.append(a)
        if a['result'] in ('certified', 'wrong'):
            break
    return dict(panel=panel, id=src['id'], truth=src['truth'], group=src['aliases'][0]['group'], name=src['aliases'][0]['name'],
                status=next((a['result'] for a in atts if a['result'] in ('certified', 'wrong')), 'open'),
                certified_by=next((a['route'] for a in atts if a['result'] == 'certified'), None), attempts=atts)


def comparators():
    w31 = {(r['panel'], r['id']): r['status'] == 'certified' for r in map(json.loads, open('experiments/results/w31-v85-cold-union/run.jsonl'))}
    union = dict(w31)
    for path, panel in (('experiments/results/w100-unflip-heldout/run.jsonl', 'w24'), ('experiments/results/w101-unflip-w6/run.jsonl', 'w6')):
        for r in map(json.loads, open(path)):
            if 'certified' in (r.get('w52_first'), r.get('pigeon_first')):
                union[(panel, r['id'])] = True
    for r in map(json.loads, open('experiments/results/w103-capacity-first/run.jsonl')):
        if r['result'] == 'certified':
            union[(r['panel'], r['id'])] = True
    return w31, union


def run(w6dir, w24dir, jobs):
    import experiments.claude_u1_union as U
    man = json.loads(MANIFEST.read_text())
    for f, h in man['files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    log = OUT / 'run.jsonl'
    done = {(json.loads(l)['panel'], json.loads(l)['id']) for l in log.open()} if log.exists() else set()
    items = [(p, wd, s) for p, wd in (('w6', w6dir), ('w24', w24dir))
             for s in json.loads((Path(wd) / 'sources.json').read_text()) if (p, s['id']) not in done]
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(lambda t: one(*t), items):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    w31, union = comparators()
    s = {}
    for panel in ('w6', 'w24'):
        g = [r for r in rows if r['panel'] == panel]
        ok = lambda r: r['status'] == 'certified'
        s[panel] = dict(n=len(g), certified=sum(ok(r) for r in g),
                        by_truth={str(t): sum(ok(r) for r in g if r['truth'] is t) for t in (True, False)},
                        by_route=dict(Counter(r['certified_by'] for r in g if ok(r))),
                        w31=sum(w31.get((panel, r['id']), False) for r in g),
                        gained_vs_w31=sum(ok(r) and not w31.get((panel, r['id']), False) for r in g),
                        lost_vs_w31=sum(not ok(r) and w31.get((panel, r['id']), False) for r in g),
                        union_prior=sum(union.get((panel, r['id']), False) for r in g),
                        gained_vs_union=sum(ok(r) and not union.get((panel, r['id']), False) for r in g),
                        lost_vs_union=sum(not ok(r) and union.get((panel, r['id']), False) for r in g),
                        wrong=sum(r['status'] == 'wrong' for r in g),
                        attempt_cpu=round(sum(a.get('cpu') or 0 for r in g for a in r['attempts']), 1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
