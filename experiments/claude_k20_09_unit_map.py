"""K20-09: unit-aware mapping of z3's complete logs whose input is the source simplified by its top-level units
(Z20-09: 10 of 57 logs do not map; K20-08: 02780 likewise). FROZEN HERE BEFORE ANY RUN.
Z20-09's complete-log driver with the mapping step changed: if the deduplicated source does not map, the source's
top-level unit closure U (plain BCP) is computed and the source simplified -- clauses satisfied by U dropped, literals
false under U removed -- in two variants (a) with the units of U kept as unit clauses, (b) without them; iso() is tried
against each (deduplicated) in turn, compared with the deduplicated logged input (z3 may log a simplified clause
twice). With a map, every simplified clause that is not a source clause is added first, as a
DRUP addition (each is RUP over the source: its removed literals are false under U, which unit propagation on the
source derives), and the mapped log follows; the rest (v21 check_drup with the repair hook, tail closure, fresh v21 check
of the written certificate) is Z20-09's code unchanged. If the driver stalls on a lemma not implied by the present
clauses (Z20-09: z3 deletes still-needed clauses), the additions alone are replayed by v21's check_drup in-process and, if
valid, written as a deletion-free oracle-cert-21 drup certificate (empty clause appended if the log lacks it) and checked
by verify_certificate_v21.py in a separate process.
Logs: Z20-09's 10 non-mapping logs (SCRATCH/y2008) and K20-08's 02780 (SCRATCH/k2008/logs), given as LOGDIR ID ... pairs.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_09_unit_map W6DIR WORK LOGDIR:ID[,ID...] [LOGDIR:ID...]
Written by Opus (Claude Opus 5.5) for todo.md task K20-09 (from Z20-09's module).
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from experiments.claude_w20_04_z3_repair import patched_checker, CAP_REPAIRS, CAP_CPU

OUT = Path('experiments/results/k20-09-unit-map')


def main(w6, work, *specs):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_u19_21_c7_z3_bve as U
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    jobs = []
    for sp in specs:
        d, ids_ = sp.split(':')
        jobs += [(d, i) for i in ids_.split(',')]
    jobs.sort(key=lambda j: (Path(j[0]) / f'{j[1]}.drat').stat().st_size)
    for logs, sid in jobs:
        raw = (Path(w6) / 'src' / f'{sid}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        drat = Path(logs) / f'{sid}.drat'
        out = dict(z3='unsat (Y20-08 run; complete log read from disk)', log_bytes=drat.stat().st_size)
        steps, inputs = [], []
        for ln in open(drat):
            p = ln.split()
            if not p:
                continue
            if p[0] == 'i':
                inputs.append([int(x) for x in p[1:-1]])
            elif p[0] == 'd':
                steps.append(('d', [int(x) for x in p[1:-1]]))
            else:
                steps.append(('a', [int(x) for x in p[:-1]]))
        ded = [list(c) for c in dict.fromkeys(tuple(sorted(c)) for c in cnf)]
        pi = U.iso(ded, inputs)
        pre = []
        out['mapping'] = 'plain' if pi is not None else None
        if pi is None:
            val = {}
            changed = True
            while changed:
                changed = False
                for c in cnf:
                    free = [l for l in c if abs(l) not in val]
                    if any(val.get(abs(l)) == (l > 0) for l in c):
                        continue
                    if len(free) == 1:
                        val[abs(free[0])] = free[0] > 0
                        changed = True
            units = [v if b else -v for v, b in val.items()]
            simp = []
            for c in cnf:
                if any(val.get(abs(l)) == (l > 0) for l in c):
                    continue
                simp.append(tuple(sorted(l for l in c if abs(l) not in val)))
            src_set = {tuple(sorted(c)) for c in cnf}
            inputs_d = [list(c) for c in dict.fromkeys(tuple(sorted(c)) for c in inputs)]   # z3 may log a simplified clause twice
            for label, cand in (('units kept', simp + [(u,) for u in units]), ('units dropped', simp)):
                cd = [list(c) for c in dict.fromkeys(c for c in cand if c)]
                if len(cd) != len(inputs_d):
                    continue
                pi = U.iso(cd, inputs_d)
                if pi is not None:
                    out['mapping'] = f'unit-simplified ({label}; {len(units)} units)'
                    pre = [list(c) for c in cd if tuple(c) not in src_set]
                    break
            out['unit_closure'] = len(units)
        out.update(inputs=len(inputs), dedup_source=len(ded), iso=pi is not None, additions=sum(k == 'a' for k, _ in steps), deletions=sum(k == 'd' for k, _ in steps))
        if pi is None:
            res[sid] = out
            print(json.dumps({sid: out}), flush=True)
            continue
        m = lambda c: [pi[abs(l)] * (1 if l > 0 else -1) for l in c]
        if any(abs(l) not in pi for _, c in steps for l in c):
            out['fresh_variables'] = True
            res[sid] = out
            continue
        steps = [('a', c) for c in pre] + [(k, m(c)) for k, c in steps]
        out['pre_additions'] = len(pre)
        env = patched_checker()
        rep = dict(n=0, lines=0, cpu=0.0, capped=0)
        t_all = time.process_time()

        def repair(c, act):
            if rep['n'] >= CAP_REPAIRS or time.process_time() - t_all > CAP_CPU:
                return None
            t = time.process_time()
            try:
                rr = V93.run_slice(lambda: V89.cdcl([list(x) for x in act] + [[-l] for l in c], Counter()), 300.0)
            except V93.Slice:
                rr = None
            rep['cpu'] += time.process_time() - t
            if not rr or rr[0] != 'UNSAT':
                rep['capped'] += 1
                return None
            ls = []
            cs = set(c)
            for p in rr[1]:
                q = list(dict.fromkeys(list(p) + list(c)))
                if any(-l in cs for l in p) or any(-l in set(q) for l in q):
                    continue
                if q:
                    ls.append(q)
            ls.append(list(c))
            rep['n'] += 1
            rep['lines'] += len(ls)
            return ls[:-1] if c else ls
        env['REPAIR'] = repair
        t = time.process_time()
        ok, why, st = env['check_drup'](cnf, steps)
        out.update(drive_ok=bool(ok), drive_reason=why, drive_cpu=round(time.process_time() - t, 1), repairs=rep['n'], repair_lines=rep['lines'],
                   repair_v89_cpu=round(rep['cpu'], 1), repair_capped=rep['capped'])
        print(json.dumps({sid: out}), flush=True)
        if ok:
            lines = env['OUTL']
            name = f'r{sid}'
            (work / f'{name}.cnf').write_bytes(raw)
            (work / f'{name}.drup').write_text(''.join(('d ' if k == 'd' else '') + ' '.join(map(str, list(c) + [0])) + '\n' for k, c in lines))
            (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof=f'{name}.drup')))
            t = time.time()
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v21.py', str(work / f'{name}.cert.json')], capture_output=True, text=True)
            info = json.loads(v.stdout.strip().splitlines()[-1]) if v.stdout.strip() else dict(verified=False, reason=v.stderr[-200:])
            out.update(cert_steps=len(lines), v21=dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 1)))
        elif why and 'not RUP' in str(why):
            import verify_certificate_v21 as V21R
            adds = [x for x in steps if x[0] == 'a']
            ok2, why2, _ = V21R.check_drup(cnf, adds)
            out['deletion_free'] = dict(ok=bool(ok2), reason=why2)
            if ok2:
                name = f'r{sid}_nodel'
                (work / f'{name}.cnf').write_bytes(raw)
                (work / f'{name}.drup').write_text(''.join(' '.join(map(str, list(c) + [0])) + '\n' for _, c in adds) + ('0\n' if not any(not c for _, c in adds) else ''))
                (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof=f'{name}.drup')))
                t = time.time()
                v = subprocess.run([sys.executable, 'verifier/verify_certificate_v21.py', str(work / f'{name}.cert.json')], capture_output=True, text=True)
                info = json.loads(v.stdout.strip().splitlines()[-1]) if v.stdout.strip() else dict(verified=False, reason=v.stderr[-200:])
                out['deletion_free'].update(cert_steps=len(adds), v21=dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 1)))
        res[sid] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        print(json.dumps({sid: out}), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
