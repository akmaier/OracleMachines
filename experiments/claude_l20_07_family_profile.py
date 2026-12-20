"""L20-07 (step 1, measurement): per-step CPU of X214's family_gate detect() -- W84.pigeon_family, X56.p0, X60.holes_of,
X213.possible -- on K20-23's six 64-hole wphp sources (W6) and the Langford sources of U19-17 / V20-20, each in its own
process after the parse; plus the clause-length profile (share of binary clauses, max length) as a candidate early test.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_07_family_profile SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task L20-07.
"""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/l20-07-family-gate')
WPHP = ['02582', '02630', '02798', '02830', '02870', '02894']


def child(path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_x213_family_pre as X213
    import experiments.claude_x214_v7k14 as X214
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    out = dict(clauses=len(cnf))
    L = Counter(len(c) for c in cnf)
    out.update(binary_share=round(L[2] / len(cnf), 3), max_len=max(L), long_clauses=sum(v for k, v in L.items() if k > 2))
    t = time.process_time()
    fam = W84.pigeon_family(cnf)
    out['pigeon_family'] = round(time.process_time() - t, 3)
    out['family'] = len(fam) if fam else 0
    if fam:
        t = time.process_time()
        p = X56.p0(cnf)[0]
        out['p0'] = round(time.process_time() - t, 3)
        if p:
            t = time.process_time()
            f2, holes = X60.holes_of(cnf)
            out['holes_of'] = round(time.process_time() - t, 3)
            out['holes'] = len(holes)
            if len(holes) >= 2 and not (len(f2) - 1) % len(holes):
                k = (len(f2) - 1) // len(holes)
                out['k'] = k
                if k <= X214.MAX_K and len(f2) <= X214.MAX_M:
                    t = time.process_time()
                    out['possible'] = bool(X213.possible(holes, k, X213.PRE_ENCS))
                    out['possible_cpu'] = round(time.process_time() - t, 3)
    t = time.process_time()
    d = X214.detect(cnf)
    out['detect_total'] = round(time.process_time() - t, 3)
    out['fired'] = bool(d)
    print(json.dumps(out), flush=True)


def main(scratch):
    S = Path(scratch)
    srcs = [(f'w6:{i}', S / 'w6' / 'src' / f'{i}.cnf') for i in WPHP]
    for res, d in (('u19-17-langford', 'u1917'), ('v20-20-langford', 'v2020')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            srcs.append((f"langford{m['n']}:{'sat' if m['truth'] else 'unsat'}", S / d / 'src' / f"{m['name']}.cnf"))
    rows = []
    for tag, p in srcs:
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_l20_07_family_profile', 'child', str(p)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        rows.append(dict(tag=tag, **(ev[-1] if ev else dict(error=pr.stderr[-200:]))))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'profile.json').write_text(json.dumps(rows, indent=1))


def _eq_one(path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x214_v7k14 as X214
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    m = len(W84.pigeon_family(cnf))
    t = time.process_time()
    d = X214.detect(cnf)
    return dict(id=Path(path).stem, m=m, fired=bool(d), detect_cpu=round(time.process_time() - t, 3))


def equivalence(w6):
    """step 2: on all W6 sources, does detect() ever fire with |pigeon_family| < 3 (the proposed early decline)?"""
    from concurrent.futures import ProcessPoolExecutor
    ps = sorted((Path(w6) / 'src').glob('*.cnf'))
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(_eq_one, map(str, ps), chunksize=8))
    small = [r for r in rows if r['m'] < 3]
    s = dict(sources=len(rows), fired=sum(r['fired'] for r in rows), small_family=len(small),
             fired_with_small_family=[r['id'] for r in small if r['fired']],
             saved_cpu_small=round(sum(r['detect_cpu'] for r in small), 1), max_saved=max((r['detect_cpu'] for r in small), default=0))
    (OUT / 'w6_equivalence.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2])
    elif sys.argv[1] == 'equivalence':
        equivalence(sys.argv[2])
    else:
        main(sys.argv[1])
