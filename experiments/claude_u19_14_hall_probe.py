"""U19-14: T19-10's Hall route (AS2's search + Regin filtering on the recovered blocks) with root failed-literal
probing as in S19-05: at the root, after arc consistency and the Hall rule to a fixpoint, every open literal is tried;
if assigning it fails (assign / arc consistency / Hall rule), it is set false and the root fixpoint is recomputed;
repeated until no literal fails. Sound: a failed literal is in no solution. Then T19-10's search from the probed root.
Target: AS9's n = 11, k = 1 UNSAT member (01a1c56c61c8b698), 600 s cap; AT1's 31 other verdicts re-checked.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_14_hall_probe AR4_WORK AS9_WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-14.
"""
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-14-hall-probe')


def solve(cnf, dec, blocks, cap=600.0):
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_t19_10_hall as H
    k, groups, owner = dec
    stats = dict(nodes=0, probes=0, probe_false=0, hall_fail=0, hall_pruned=0)
    t0 = time.process_time()
    env = {}
    src = Path(AS2.__file__).read_text()
    a, b = src.index('def solve(cnf, dec):'), src.index('    def rec(T, F, done=False):')
    exec(compile(src[a:b].replace('def solve(cnf, dec):', 'def setup(cnf, dec):') + '    return assign, ac\n', 'as2_setup', 'exec'), AS2.__dict__ | env, env)
    assign, ac = env['setup'](cnf, dec)

    def hall(T, F):
        while True:
            pruned = []
            for blk in blocks:
                r = H.regin(blk, F)
                if r is None:
                    stats['hall_fail'] += 1
                    return False
                pruned += [l for l in r if l not in F]
            if not pruned:
                return True
            stats['hall_pruned'] += len(pruned)
            if any(l in T for l in pruned):
                return False
            F.update(pruned)
            dirty = {g for l in pruned for g in owner[l]}
            for g in dirty:
                if any(z in T for z in groups[g]):
                    continue
                left = [z for z in groups[g] if z not in F]
                if not left:
                    return False
                if len(left) == 1 and not assign(T, F, left[0]):
                    return False
            if not ac(T, F, dirty):
                return False

    def tick():
        if time.process_time() - t0 > cap:
            raise TimeoutError

    def rec(T, F, done=False):
        stats['nodes'] += 1
        tick()
        if not done and not ac(T, F):
            return None
        if not hall(T, F):
            return None
        best = None
        for gi, g in enumerate(groups):
            if any(z in T for z in g):
                continue
            left = [z for z in g if z not in F]
            if not left:
                return None
            if best is None or len(left) < len(best[1]):
                best = (gi, left)
        if best is None:
            return T
        for l in best[1]:
            T2, F2 = set(T), set(F)
            if assign(T2, F2, l) and ac(T2, F2, {gk for x in F2 - F for gk in owner[x]}):
                out = rec(T2, F2, True)
                if out is not None:
                    return out
        return None
    try:
        T0, F0 = set(), set()
        if not (ac(T0, F0) and hall(T0, F0)):
            return None, stats
        changed = True
        while changed:
            changed = False
            for y in [y for y in owner if y not in T0 and y not in F0]:
                if y in T0 or y in F0:
                    continue
                tick()
                stats['probes'] += 1
                T2, F2 = set(T0), set(F0)
                if not (assign(T2, F2, y) and ac(T2, F2, {gk for x in F2 - F0 for gk in owner[x]}) and hall(T2, F2)):
                    stats['probe_false'] += 1
                    F0.add(y)
                    changed = True
                    if not (ac(T0, F0, set(owner[y])) and hall(T0, F0)):
                        stats['probe_cpu'] = round(time.process_time() - t0, 2)
                        return None, stats
        stats['probe_cpu'] = round(time.process_time() - t0, 2)
        return rec(T0, F0, True), stats
    except TimeoutError:
        return 'timeout', stats


def main(ar4, as9):
    sys.path.insert(0, 'verifier')
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_t19_10_hall as H
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    t10 = {r['source']: r for r in json.loads(Path('experiments/results/t19-10-hall/run.json').read_text())['rows']}
    order = []
    for work, res in ((as9, 'as9-futoshiki-large'), (ar4, 'ar4-futoshiki')):
        man = {m['name']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        ps = sorted(Path(work, 'src').glob('*.cnf'), key=lambda p: p.stem != '01a1c56c61c8b698')
        order += [(res, p, man[p.stem]) for p in ps]
    rows = []
    for res, p, m in order:
        cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
        t = time.process_time()
        dec, _ = AS2.decode(cnf)
        blocks = H.families(*dec) if dec else None
        if blocks is None:
            verdict, stats = 'declined', {}
        else:
            ch, stats = solve(cnf, dec, blocks)
            if ch == 'timeout':
                verdict = 'timeout'
            elif ch is None:
                verdict = 'UNSAT'
            else:
                model = {abs(l): (l in ch) == (l > 0) for l in dec[2]}
                verdict = 'SAT' if all(any(model.get(abs(l)) == (l > 0) for l in c) for c in cnf) else 'model fails'
        rows.append(dict(set=res, source=p.stem, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], verdict=verdict,
                         cpu=round(time.process_time() - t, 2), t19_10=t10[p.stem]['verdict'], at1=t10[p.stem]['at1'], **stats))
        print(json.dumps(rows[-1]), flush=True)
    exact = lambda r: r['verdict'] == ('SAT' if r['truth'] else 'UNSAT')
    s = dict(load=os.getloadavg(), sources=len(rows), exact=sum(exact(r) for r in rows),
             wrong=[r['source'] for r in rows if r['verdict'] in ('SAT', 'UNSAT') and not exact(r)],
             changed_vs_at1=[(r['source'], r['at1'], r['verdict']) for r in rows if r['verdict'] != r['at1']],
             target=next(r for r in rows if r['source'] == '01a1c56c61c8b698'))
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
