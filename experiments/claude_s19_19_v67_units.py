"""S19-19: does v67 decide Skyscraper / Futoshiki members faster with the Latin route's root propagation as a
preprocessing hint? Not a union change: on AR4's 20 and AQ4's 12 frozen blinded sources, v67 alone (V67.route, 10 s
slice) vs v67 on the source plus the units the Latin route's root propagation yields (AS2.decode; the exactly-one
propagation and arc consistency fixpoint at the root, as AS2.solve's first step -- sound, so the formula's satisfiability
is unchanged). Reported: verdicts, v67 CPU with and without the units, number of units, preprocessing CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_19_v67_units SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task S19-19.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/s19-19-v67-units')


def root_units(cnf):
    import experiments.claude_as2_latin_route as AS2
    dec, why = AS2.decode(cnf)
    if dec is None:
        return None, why
    k, groups, owner = dec
    captured = {}
    orig = AS2.solve

    # reuse AS2.solve's propagation by running it with PROBE off and stopping before branching: emulate via a one-node rec
    nog = {}
    from collections import defaultdict
    nogd = defaultdict(set)
    for c in cnf:
        if len(c) == 2 and -c[0] in owner and -c[1] in owner:
            nogd[-c[0]].add(-c[1])
            nogd[-c[1]].add(-c[0])
    T, F = set(), set()
    changed = True
    while changed:                                # unit groups and arc consistency to a fixpoint (AS2's rules)
        changed = False
        for gi, g in enumerate(groups):
            if any(z in T for z in g):
                continue
            left = [z for z in g if z not in F]
            if not left:
                return [], 'conflict'
            if len(left) == 1:
                x = left[0]
                T.add(x)
                for gj in owner[x]:
                    for y in groups[gj]:
                        if y != x and y not in F:
                            F.add(y)
                F |= nogd[x]
                changed = True
        for y in owner:
            if y in T or y in F:
                continue
            for gj in {gj for z in nogd[y] for gj in owner[z]}:
                if y in groups[gj] or any(z in T for z in groups[gj]):
                    continue
                left = [z for z in groups[gj] if z not in F]
                if left and all(z in nogd[y] for z in left):
                    F.add(y)
                    changed = True
                    break
    return [(x,) for x in T] + [(-y,) for y in F], 'ok'


def main(scratch):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v67_ordered_certified as V67
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for res, d in (('ar4-futoshiki', 'ar4'), ('aq4-skyscrapers', 'aq4')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            cnf = [tuple(c) for c in VM.read_dimacs((Path(scratch) / d / 'src' / f"{m['name']}.cnf").read_bytes())]

            def v67(cl):
                t = time.process_time()
                try:
                    r = V93.run_slice(lambda: V67.route(cl, Counter()), 10.0)
                except V93.Slice:
                    r = None
                ans = None if not r else r[0]
                return ('SAT' if ans is True else 'UNSAT' if ans is False else 'none'), round(time.process_time() - t, 2)
            a, ta = v67(cnf)
            t = time.process_time()
            units, why = root_units(cnf)
            tp = round(time.process_time() - t, 2)
            b, tb = v67(cnf + units) if units is not None else ('n/a', None)
            rows.append(dict(set=res, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], v67=a, v67_cpu=ta, units=len(units) if units else 0,
                             prep=why, prep_cpu=tp, v67_units=b, v67_units_cpu=tb))
            print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
