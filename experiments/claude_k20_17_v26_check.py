"""K20-17: verifier v26 (v1's linear_modq with per-clause forbidden-tuple enumeration) against v1 on the Z3 Tseitin
linear_modq certificates (Z20-20's 11 in SCRATCH/z2020, Z20-11's 6 large ones in SCRATCH/z2011/lin): both verdicts and
check wall time, each in a separate process (v1 on the oracle-cert-1 file, v26 on the same certificate rewritten with
format 'oracle-cert-26'). Mutations on the 80-vertex certificate 8340192a... is n = 40; on Z20-20's first file: (1) a vertex
term's constant + 1, (2) a vertex's first listed clause replaced by another vertex's clause, (3) the first term's
multiplier + 1, (4) unchanged copy -- v1 and v26 must agree on every one (1-3 rejected, 4 accepted).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_17_v26_check SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task K20-17.
"""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

OUT = Path('experiments/results/k20-17-v26-check')


def run(verifier, cert):
    t = time.time()
    v = subprocess.run([sys.executable, verifier, str(cert)], capture_output=True, text=True)
    line = next((l for l in v.stdout.splitlines() if '"verified"' in l and 'certificate' in l), '{}')
    d = json.loads(line)
    return dict(verified=d.get('verified'), reason=d.get('reason'), wall=round(time.time() - t, 2))


def main(scratch, work):
    S, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    certs = sorted((S / 'z2020').glob('*.cert.json')) + sorted((S / 'z2011' / 'lin').glob('*.cert.json'))
    rows = []
    for c in certs:
        name = c.name[:-len('.cert.json')]
        d = work / name
        d.mkdir(exist_ok=True)
        shutil.copyfile(c.with_name(name + '.cnf'), d / f'{name}.cnf')
        cert = json.loads(c.read_text())
        (d / f'{name}.cert.json').write_text(json.dumps(cert))
        a = run('verifier/verify_certificate.py', d / f'{name}.cert.json')
        (d / f'{name}.cert.json').write_text(json.dumps(dict(cert, format='oracle-cert-26')))
        b = run('verifier/verify_certificate_v26.py', d / f'{name}.cert.json')
        rows.append(dict(name=name, vertices=len(cert['vertices']), v1=a, v26=b, agree=a['verified'] == b['verified']))
        print(json.dumps(rows[-1]), flush=True)
    base = json.loads(certs[0].read_text())
    name = certs[0].name[:-len('.cert.json')]
    muts = {}
    vt = next(i for i, t in enumerate(base['terms']) if t['kind'] == 'vertex')
    m1 = copy.deepcopy(base); m1['terms'][vt]['c'] += 1
    m2 = copy.deepcopy(base); m2['vertices'][0][1][0] = base['vertices'][1][1][0]
    m3 = copy.deepcopy(base); m3['terms'][0]['mult'] += 1
    for tag, m in (('constant + 1', m1), ('foreign clause in a vertex', m2), ('multiplier + 1', m3), ('unchanged', copy.deepcopy(base))):
        d = work / ('mut_' + tag.replace(' ', '_'))
        d.mkdir(exist_ok=True)
        shutil.copyfile(certs[0].with_name(name + '.cnf'), d / f'{name}.cnf')
        (d / f'{name}.cert.json').write_text(json.dumps(m))
        a = run('verifier/verify_certificate.py', d / f'{name}.cert.json')
        (d / f'{name}.cert.json').write_text(json.dumps(dict(m, format='oracle-cert-26')))
        b = run('verifier/verify_certificate_v26.py', d / f'{name}.cert.json')
        muts[tag] = dict(v1=a, v26=b)
        print(json.dumps({tag: muts[tag]}), flush=True)
    s = dict(certificates=len(rows), all_agree=all(r['agree'] for r in rows), v26_accepted=sum(r['v26']['verified'] is True for r in rows),
             wall_v1=round(sum(r['v1']['wall'] for r in rows), 2), wall_v26=round(sum(r['v26']['wall'] for r in rows), 2),
             mutations_agree=all(v['v1']['verified'] == v['v26']['verified'] for v in muts.values()),
             mutations_ok=all(v['v26']['verified'] is (k == 'unchanged') for k, v in muts.items()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows, mutations=muts), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
