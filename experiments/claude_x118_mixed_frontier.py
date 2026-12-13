"""X118: where the clock goes on mixed k = 3 weak PHP (growing-family bound / failing step, after X107 / X113 / X115).

X107 / X113 / X115: renamed G1-G3 mixes at k = 3 stay uncertified at n >= 16 (G2 at n = 16 once), while k = 2 is
certified up to n = 32 by shape+canon. Here v7e's shape route (the route that certifies the mixes at k = 2) is run
stage by stage in one cold process per input with a long budget (RLIMIT_CPU = 300 s, each class's CDCL capped at
120 s), and every stage is timed:
  holes     X60.holes_of
  split     Y2's artificial_split (canon_signed classes in source order vs inv_key classes)
  order     X103's search with the first-largest rule (v7e), all holes, early-exit set; only if the split fires
  classes   canon_signed classes of the (ordered) holes
  cdcl      per class: V89 CDCL on the class representative's local clauses + the verifier's tree counter
            (as X73's 'tree' arm), with its proof lines after X54's trim
  verify    verify_certificate_v4 on the assembled certificate
Inputs: G1 sinz/adder, G2 order/commander/totalizer, G3 bubble/sinz/commander (X107's mixes); k = 3, n = 8, 12, 16,
24; base bytes and X75's transform at seed 118118; controls G1 k = 2, n = 16, 32. The first stage whose cumulative
CPU passes 10 s is reported per input.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x118_mixed_frontier WORKDIR
  python3 -m experiments.claude_x118_mixed_frontier one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X118.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x118-mixed-frontier')
FAMILIES = {'G1': ('sinz', 'adder'), 'G2': ('order', 'commander', 'totalizer'), 'G3': ('bubble', 'sinz', 'commander')}


def worker(cnf_path, outdir):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (300, 301))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x54_trimmed_hole_proof as X54
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x103_target_cells as X103
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate as V1
    import verify_certificate_v4 as V4
    import verify_model as VM
    X103.RULE[0] = 'first_largest'
    say = lambda **kw: print(json.dumps(kw), flush=True)
    raw = Path(cnf_path).read_bytes()
    t = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say(stage='parse', cpu=round(time.process_time() - t, 3))
    t = time.process_time()
    fam, holes = X60.holes_of(cnf)
    say(stage='holes', cpu=round(time.process_time() - t, 3), holes=len(holes), max_local=max(len(h['local']) for h in holes))
    t = time.process_time()
    split = Y2.artificial_split(holes, V4)
    say(stage='split', cpu=round(time.process_time() - t, 3), split=split)
    if split:
        t = time.process_time()
        st, kn = Counter(), set()
        holes = [dict(zip(('lits', 'local'), X103.order_hole(h['lits'], h['local'], st, kn))) for h in holes]
        say(stage='order', cpu=round(time.process_time() - t, 3), refines=st['refines'])
    t = time.process_time()
    m, n = len(fam), len(holes)
    k = (m - 1) // n
    cls = {}
    for i, h in enumerate(holes):
        cls.setdefault(V4.canon_signed(h['lits'], h['local']), []).append(i)
    say(stage='classes', cpu=round(time.process_time() - t, 3), classes=len(cls), sizes=sorted(len(v) for v in cls.values()))
    out = [None] * n
    for members in cls.values():
        c0 = members[0]
        h0 = holes[c0]
        top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
        p = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(p, Counter()), 120)
        except (V93.Slice, TimeoutError):
            r = None
        cdcl = time.process_time() - t
        if r is None or r[0] != 'UNSAT':
            say(stage='cdcl', cpu=round(cdcl, 3), local=len(h0['local']), members=len(members), result='slice' if r is None else r[0])
            say(final='incomplete')
            return
        t = time.process_time()
        proof = X54.trim(p, [list(c) for c in r[1]])
        say(stage='cdcl', cpu=round(cdcl, 3), trim_cpu=round(time.process_time() - t, 3), local=len(h0['local']), members=len(members),
            raw_lines=len(r[1]), lines=len(proof))
        out[c0] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=proof)
        for i in members[1:]:
            out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=c0, signed=True)
    name = Path(cnf_path).stem
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    pth = Path(outdir) / f'{name}.cert.json'
    pth.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                   pigeons=[list(c) for c in fam], holes=out)))
    t = time.process_time()
    ok, why = V4.verify(pth)
    say(stage='verify', cpu=round(time.process_time() - t, 3), ok=ok, reason=why)
    say(final='verified' if ok else 'rejected')


def call(path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x118_mixed_frontier', 'one', str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    stages = [e for e in ev if 'stage' in e]
    cum, first_over = 0.0, None
    for e in stages:
        cum += e['cpu'] + e.get('trim_cpu', 0)
        if first_over is None and cum > 10:
            first_over = e['stage']
    return dict(result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'), stages=stages,
                total_cpu=round(cum, 3), first_stage_over_10s=first_over, stderr=None if fin or pr.returncode in (-24, -9, 152, 137) else pr.stderr[-300:])


def main(work):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x58_shape_refusal as X58
    import experiments.claude_x75_class_invariance as X75
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = []
    cases = [(g, 3, n) for g in FAMILIES for n in (8, 12, 16, 24)] + [('G1', 2, 16), ('G1', 2, 32)]
    for g, k, n in cases:
        fs = FAMILIES[g]
        cnf = X58.php(k, n, [fs[j % len(fs)] for j in range(n)])
        for pres, c in (('base', cnf), ('t0', X75.transform(cnf, 118118))):
            text = W6.dimacs([list(x) for x in c]).encode()
            p = work / 'src' / f'{g}_k{k}_n{n}_{pres}.cnf'
            p.write_bytes(text)
            items.append(dict(id=p.stem, family=g, k=k, n=n, presentation=pres, sha256=hashlib.sha256(text).hexdigest(), path=str(p)))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for it, r in zip(items, ex.map(lambda it: call(it['path'], work / 'certs'), items)):
            row = dict({k: v for k, v in it.items() if k != 'path'}, **r)
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(id=row['id'], result=row['result'], total=row['total_cpu'], over=row['first_stage_over_10s'],
                                  stages=[(e['stage'], e['cpu']) for e in row['stages']])), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:4])
    else:
        main(sys.argv[1])
