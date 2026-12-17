"""AR10: AQ2's observation as a union front check.
PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k25f = v7k23 (experiments.claude_x257_cdcl_first) with a front check: when the DIMACS header announces more than
200,000 clauses, level-0 unit propagation runs first (occurrence lists, queue); if it reaches a conflict, the RUP
certificate whose proof is the single empty line is written in X1's format (oracle-cert-1, kind 'rup', NAME.rup), checked
in-process by verify_rup_array (v1's acceptance) and reported as certified (route 'up_front'); otherwise -- and for every source with at most 200,000 clauses -- v7k23 runs unchanged. On sources of at most 200,000
clauses v7k25f executes v7k23's code (one header read more), so its decisions there equal v7k23's by construction.
(A first draft handed the conflict to X1's 'cdcl' plan; measured before the freeze, X1's route plus its v1 check
exceeded the 10 s CPU limit on AP4's 300k-clause source, so the front check writes the 1-line certificate itself.)
Sources: the panel sources over 200,000 clauses among AQ6's 134 (AR6's WORK/src): AP4's four 15 x 15 sources.
Arms: v7k25f and v7k23, three paired calls each (AE6.call, one 10 s clock, alternating order), v11 replay.
Prediction: v7k25f decides both count-mismatch members (UNSAT) within 10 s in all runs; the two solvable members keep
v7k23's result.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ar10_up_front run SRCDIR WORK
  python3 -m experiments.claude_ar10_up_front one CNF TRUTH OUTDIR NAME   (v7k25f worker)
Written by Opus (Claude Opus 5.5) for todo.md task AR10.
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ar10-up-front')
ARMS = {'v7k25f': 'experiments.claude_ar10_up_front', 'v7k23': 'experiments.claude_x257_cdcl_first'}
BIG = 200_000


def header_clauses(path):
    with open(path, 'rb') as f:
        for line in f:
            if line.startswith(b'p cnf'):
                return int(line.split()[3])
            if not line.startswith(b'c'):
                return None
    return None


def up_conflict(cnf):
    val, occ = {}, defaultdict(list)
    queue = []
    for i, c in enumerate(cnf):
        if not c:
            return True
        for l in c:
            occ[-l].append(i)
        if len(c) == 1:
            queue.append(c[0])
    while queue:
        l = queue.pop()
        if val.get(abs(l)) is not None:
            if val[abs(l)] != (l > 0):
                return True
            continue
        val[abs(l)] = l > 0
        for i in occ[l]:                              # clauses containing -l lost a literal
            free, sat = None, False
            nfree = 0
            for x in cnf[i]:
                v = val.get(abs(x))
                if v is None:
                    nfree += 1
                    free = x
                elif v == (x > 0):
                    sat = True
                    break
            if sat:
                continue
            if nfree == 0:
                return True
            if nfree == 1:
                queue.append(free)
    return False


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    n = header_clauses(cnf_path)
    if n is not None and n > BIG:
        import verify_model as VM
        t = time.process_time()
        cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
        hit = up_conflict(cnf)
        print(json.dumps(dict(attempt='up_front', result='conflict' if hit else 'none', route_cpu=round(time.process_time() - t, 3),
                              cpu=round(time.process_time(), 3))), flush=True)
        if hit:                                       # the proof is the single empty line; write it in X1's format
            import hashlib
            import verify_rup_array as VRA
            raw = Path(cnf_path).read_bytes()
            h = hashlib.sha256(raw).hexdigest()
            out = Path(outdir)
            (out / f'{name}.rup').write_text('0\n')
            p = out / f'{name}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'{name}.rup')))
            (out / f'{name}.cnf').write_bytes(raw)
            ok, why, _ = VRA.check_rup([list(c) for c in cnf], [[]])
            wrong = truth in ('True', 'False') and truth == 'True'
            r = 'certified' if ok and not wrong else 'wrong' if wrong else 'rejected'
            print(json.dumps(dict(attempt='up_front', result=r, answer=False, kind='rup', reason=why, cpu=round(time.process_time(), 3))), flush=True)
            if r in ('certified', 'wrong'):
                print(json.dumps(dict(final=r, route='up_front', answer=False, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
                return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(srcdir, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    srcs = sorted(p for p in Path(srcdir).glob('*.cnf') if (header_clauses(p) or 0) > BIG)
    man = {m['name']: m for m in json.loads(Path('experiments/results/ap4-nonogram/manifest.json').read_text())}
    rows = []
    for k, p in enumerate(srcs):
        for j in range(3):
            row = dict(name=p.stem, truth=man[p.stem]['truth'], kind=man[p.stem]['kind'], run=j)
            for a in (('v7k25f', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k25f')):
                nm = f'{p.stem}_r{j}__{a}'
                r = AE6.call(ARMS[a], p, certs, nm)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
                row[a] = r
            rows.append(row)
            print(json.dumps(row), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified' and str(r[a].get('replay', '')).endswith('ok')
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    s = dict(load=os.getloadavg(), sources=len(srcs), runs=len(rows),
             decided={a: {f'{r["name"]}:{r["kind"]}': sum(ok(x, a) for x in rows if x['name'] == r['name']) for r in rows} for a in ARMS},
             wrong=sum(ok(r, a) and ans(r, a) != r['truth'] for r in rows for a in ARMS),
             cpu={a: {r['name']: [x[a]['cpu'] for x in rows if x['name'] == r['name']] for r in rows} for a in ARMS})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
