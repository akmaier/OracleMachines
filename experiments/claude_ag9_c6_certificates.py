"""AG9: which C6 recognitions have a cheaply constructible capacity certificate? The 11 C6 timeouts of the frozen W6 run
and, per encoding family, the largest solved C6 sibling of the same capacity k.

Per source (each in its own process, 120 s CPU cap): AF6's Hall route unchanged -- holes (X60, AE3's positive-family
fallback), per hole either v4's syntactic 'subsets' justification (local clauses = all negated (c+1)-subsets) or a CDCL
capacity proof (AE5), the capacitated matching, the Hall set S / Q, an oracle-cert-4 capacity_hall certificate, verified
by verifier v4 on the original bytes. Reported separately:
  membership          AC16's C6 test (from AC16's ledger)
  certificate         whether a Hall violation with justified holes exists (route result)
  search cost         route CPU up to the certificate (structure, capacities, matching)
  replay              v4's verdict and CPU on the original bytes
  per hole            justification kind (subsets / CDCL proof) and its CPU
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag9_c6_certificates W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AG9.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import re
import resource
import subprocess
import sys

OUT = Path('experiments/results/ag9-c6-certificates')
TIMEOUTS = ('02498', '02502', '02582', '02774', '02798', '02806', '02830', '02838', '02870', '02894', '02902')


def child(path, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (120, 121))
    sys.path.insert(0, 'verifier')
    import experiments.claude_af6_hall_fixes as AF6
    import verify_model as VM
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    print(json.dumps(AF6.run(cnf, raw, work, name)), flush=True)


def one(item):
    sid, name, role, path, work = item
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ag9_c6_certificates', 'child', path, work, sid],
                        capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    res = ev[-1] if ev else dict(result='timeout (120 s)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')
    return dict(id=sid, name=name, role=role, **res, process_cpu=round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3))


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    cells = {json.loads(l)['id'][3:]: json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl') if json.loads(l)['id'].startswith('w6:')}
    U = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/x251-php-table/w6/run.jsonl')}
    fam = lambda n: re.sub(r'_\d+$', '', n)                                  # e.g. wphp_bubble_3_64 -> wphp_bubble_3
    items = []
    for i in TIMEOUTS:
        assert cells[i]['cell'] == 'C6'
        items.append((i, U[i]['name'], 'timeout', str(Path(w6) / 'src' / f'{i}.cnf'), work))
        sib = [j for j in cells if cells[j]['cell'] == 'C6' and U[j]['truth'] is False and U[j]['v7k17']['result'] == 'certified'
               and fam(U[j]['name']) == fam(U[i]['name'])]
        if not sib and U[i]['name'].startswith('wphp_'):
            sib = [j for j in cells if cells[j]['cell'] == 'C6' and U[j]['truth'] is False and U[j]['v7k17']['result'] == 'certified'
                   and re.fullmatch(r'wphp_\d+_\d+', U[j]['name'])]
        if not sib and U[i]['name'].startswith('a240'):
            sib = [j for j in cells if cells[j]['cell'] == 'C6' and U[j]['v7k17']['result'] == 'certified' and U[j]['name'].startswith('a240_k3')]
        if sib:
            j = max(sib, key=lambda j: cells[j]['clauses'])
            if j not in [x[0] for x in items]:
                items.append((j, U[j]['name'], f'sibling of {i}', str(Path(w6) / 'src' / f'{j}.cnf'), work))
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, items)
    for r in rows:
        r['membership'] = 'C6' if cells[r['id']]['cell'] == 'C6' else cells[r['id']]['cell']
        r['portfolio_frozen'] = U[r['id']]['v7k17']['result']
    s = dict(n=len(rows), load=[load0, os.getloadavg()],
             certified=[(r['id'], r['name'], r['role'][:7], r.get('cpu'), r.get('verify_cpu'), r.get('subset_holes'), r.get('Q')) for r in rows if r['result'] == 'certified'],
             not_certified=[(r['id'], r['name'], r['role'][:7], r['result'], r.get('cpu')) for r in rows if r['result'] != 'certified'])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
