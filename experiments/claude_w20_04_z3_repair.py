"""W20-04 / W20-05: repair z3's DRAT logs into checked refutations of the source.
Logs: z3 (python API 5.5, SolverFor('QF_FD'), from_file, sat.drat.file; U19-21's calls) on the source; 'i' lines matched
to the deduplicated source by U19-21's iso() (verified exact); additions / deletions mapped through it.
Repair driver: verifier v21's check_drup executed from its own source with one hook at the 'lemma not RUP' exit (no
other change): when an addition C is not RUP over the clauses currently present (deletions honoured), V89 runs on those
clauses (the watched clauses not deleted plus the level-0 literals, all implied by the source) with the units of -C,
300 s cap; each line p of its refutation is inserted as p v C (RUP over the present clauses: under -C it is p's own RUP
step), then C is re-checked. If the log ends without the empty clause, the same repair is applied to the empty clause
(V20-04's tail). The output -- the log's steps with the repair lines inserted -- is written as an oracle-cert-21 'drup'
certificate and checked from scratch by verifier/verify_certificate_v21.py (separate process). Repairs capped at 200
per source and 2 h CPU in total.
Sources: w6:03161 (W20-05; V20-03: first non-RUP lemma at step 141,015; log re-generated here), w6:03117 (W20-04;
z3-UNSAT in 811 s in U19-21); w6:02780 (W20-04) is not attempted: V20-03 found no variable map (z3 logs simplified,
renumbered inputs; only 230 / 1,365 variables fixed by the unchanged 4-clauses).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_04_z3_repair W6DIR WORK ID [ID ...]
Written by Opus (Claude Opus 5.5) for todo.md tasks W20-04 and W20-05.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/w20-04-z3-repair')
CAP_REPAIRS, CAP_CPU = 200, 7200.0


def patched_checker():
    import verify_certificate_v21 as V21
    src = Path(V21.__file__).read_text()
    a, b = src.index('def check_drup(cnf, steps):'), src.index('def read_steps(path):')
    body = src[a:b]
    old = "        if not implied(c):\n            return False, f'lemma not RUP: {list(c)[:8]}', st\n"
    new = ("        if not implied(c):\n"
           "            act = [[(x >> 1) * (-1 if x & 1 else 1) for x in cls[i]] for i in range(len(cls)) if not dead[i]] + [[(x >> 1) * (-1 if x & 1 else 1)] for x in trail]\n"
           "            ex = REPAIR(c, act)\n"
           "            if ex is None:\n"
           "                return False, f'lemma not RUP (unrepaired): {list(c)[:8]}', st\n"
           "            for e in ex:\n"
           "                if not implied(e):\n"
           "                    return False, 'repair line not RUP', st\n"
           "                OUTL.append(('a', e))\n"
           "                add(e)\n"
           "            if not implied(c):\n"
           "                return False, 'repaired lemma still not RUP', st\n")
    assert body.count(old) == 1
    body = body.replace(old, new)
    old2 = "        if kind == 'd':\n"
    assert body.count(old2) == 1
    body = body.replace(old2, old2 + "            OUTL.append(('d', c))\n")
    old4 = "        if not c:\n            return True, None, st\n"
    assert body.count(old4) == 1
    body = body.replace(old4, "        OUTL.append(('a', c))\n" + old4)
    old3 = "    return False, 'no empty clause', st\n"
    body = body.replace(old3, ("    if inconsistent:\n"
                               "        OUTL.append(('a', []))\n"
                               "        return True, 'closed (empty clause appended)', st\n"
                               "    if not inconsistent:\n"
                               "        act = [[(x >> 1) * (-1 if x & 1 else 1) for x in cls[i]] for i in range(len(cls)) if not dead[i]] + [[(x >> 1) * (-1 if x & 1 else 1)] for x in trail]\n"
                               "        ex = REPAIR([], act)\n"
                               "        if ex is not None:\n"
                               "            for e in ex:\n"
                               "                if not implied(e):\n"
                               "                    return False, 'tail line not RUP', st\n"
                               "                OUTL.append(('a', e))\n"
                               "                if not e:\n"
                               "                    return True, 'closed by tail', st\n"
                               "                add(e)\n") + old3)
    env = dict(V21.__dict__)
    env.update(OUTL=[], REPAIR=None)
    exec(compile(body, 'v21_repair', 'exec'), env)
    return env


def main(w6, work, *ids):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import z3
    import experiments.claude_u19_21_c7_z3_bve as U
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for sid in ids:
        raw = (Path(w6) / 'src' / f'{sid}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        drat = work / f'{sid}.drat'
        z3.set_param('sat.drat.file', str(drat))
        s = z3.SolverFor('QF_FD')
        s.from_file(str(Path(w6) / 'src' / f'{sid}.cnf'))
        t = time.process_time()
        r = s.check()
        out = dict(z3=str(r), z3_cpu=round(time.process_time() - t, 1))
        if r != z3.unsat:
            res[sid] = out
            continue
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
        steps = [(k, m(c)) for k, c in steps]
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
        res[sid] = out
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        print(json.dumps({sid: out}), flush=True)
        try:
            drat.unlink()
        except OSError:
            pass


if __name__ == '__main__':
    main(*sys.argv[1:])
