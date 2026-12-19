"""V20-11: lineage and recognisers for the 7 C7 sources still undecided after U19-21 (z3 1,800 s, V89 3,600 s, BVE + V89).
Per source (W6's original bytes, S/w6/src/ID.cnf; names from W6's sources.json aliases, used only for this report):
  structure   clause-length histogram, variable occurrence histogram, clause groups by variable set (XOR groups:
              all 2^(k-1) clauses of one parity; NAE pairs: a clause and its full negation)
  recognisers AG1's eight isolated routes (ordering, drop_pred, matching, totalizer, hall, hall_csp_pm seeds 0-2), each in
              its own process under AG1's 10 s CPU clock (AG1.route_child unchanged); plus the existing wide-XOR route
              (V47.detect_wide, V40.solve) in its own process under the same clock, its 'xor' certificate written and
              checked by verifier/verify_certificate_v11.py (separate process)
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_v20_11_c7_lineages W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task V20-11.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/v20-11-c7-lineages')
IDS = ['02814', '02638', '03281', '03107', '02284', '03141', '03121']
ROUTES = ('ordering', 'drop_pred', 'matching', 'totalizer', 'hall', 'hall_csp_pm:0', 'hall_csp_pm:1', 'hall_csp_pm:2')


def structure(cnf):
    cs = [tuple(sorted(set(c))) for c in cnf]
    g = defaultdict(set)
    for c in cs:
        g[tuple(sorted(abs(l) for l in c))].add(c)
    xor = sum(1 for vs, s in g.items() if len(vs) >= 2 and len(s) == 2 ** (len(vs) - 1) and len({sum(l < 0 for l in c) % 2 for c in s}) == 1)
    S = set(cs)
    nae = sum(1 for c in cs if tuple(sorted(-l for l in c)) in S) // 2
    occ = Counter(abs(l) for c in cs for l in c)
    return dict(clauses=len(cs), vars=len(occ), lengths=dict(sorted(Counter(map(len, cs)).items())),
                occurrences=dict(Counter(occ.values()).most_common(4)), xor_groups=xor, nae_pairs=nae)


def xor_child(cnf_path, work):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v40_xor_reasoning as V40
    import experiments.claude_v47_wide_xor as V47
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    eqs = V47.detect_wide(cnf)
    sel = V40.solve(eqs) if eqs else None
    out = dict(equations=len(eqs), cpu=None)
    if sel is None:
        out.update(result='no xor refutation' if eqs else 'no structure')
    else:
        name = Path(cnf_path).stem
        (Path(work) / f'{name}.cnf').write_bytes(raw)
        (Path(work) / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', kind='xor', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                                     equations=[[list(eqs[i][0]), eqs[i][1]] for i in sel])))
        out.update(result='UNSAT candidate', used=len(sel))
    out['cpu'] = round(time.process_time(), 3)
    print(json.dumps(out), flush=True)


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    names = {r['id']: r for r in json.loads((Path(w6) / 'sources.json').read_text())}
    rows = []
    for i in IDS:
        p = Path(w6) / 'src' / f'{i}.cnf'
        cnf = VM.read_dimacs(p.read_bytes())
        al = names[i]['aliases'][0]
        row = dict(id=f'w6:{i}', name=al['name'], group=al.get('group'), panel=al.get('panel'), truth=names[i]['truth'], **structure(cnf))
        rec = {}
        for r in ROUTES:
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag1_complement_ledger', 'route', r, str(p)], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            rec[r] = ev[-1]['result'] if ev else ('timeout' if pr.returncode < 0 or 'CPU' in pr.stderr or pr.returncode == 152 else f'error {pr.stderr[-120:]}')
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_v20_11_c7_lineages', 'xor', str(p), str(work)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        x = ev[-1] if ev else dict(result='timeout' if pr.returncode != 0 else 'error')
        if x.get('result') == 'UNSAT candidate':
            t = time.time()
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(work / f'{i}.cert.json')], capture_output=True, text=True)
            x.update(v11=v.stdout.strip()[-80:], v11_rc=v.returncode, v11_wall=round(time.time() - t, 2),
                     result='UNSAT (v11 ACCEPT)' if v.returncode == 0 else 'rejected')
        rec['xor_v47'] = x
        row['recognisers'] = rec
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'xor':
        xor_child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])
