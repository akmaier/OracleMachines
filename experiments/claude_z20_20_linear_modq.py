"""Z20-20: v1's linear_modq certificate for the Z3 Tseitin sources (W20-03 correction), against the union's transcript_modq.
Sources: w6:03281 (tseitin3_d4_renamed_80) and Y20-10's ten generated members (n = 40-640 vertices, frozen manifest /
bytes). Builder: experiments.claude_v110_random_3lin.find(cnf, 3) (V105's terms over edge groups and constraint
vertices -- the shape of v1's 'linear_modq'), written as oracle-cert-1 kind linear_modq and checked by
verifier/verify_certificate.py (v1) in a separate process. Compared with the transcript_modq certificate the union
emitted for the same bytes (W20-19's for 03281, Y20-10's certs/) checked by verify_certificate_v11.py: bytes, check wall.
Harness fixes after the first run (no verifier or builder change): V105's vertices list their groups as literal lists,
v1 expects group indices (converted); v1 prints one line per certificate and then a summary line (the per-certificate
line is read).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_20_linear_modq SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-20.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-20-linear-modq')


def vrun(verifier, cert):
    t = time.time()
    v = subprocess.run([sys.executable, verifier, str(cert)], capture_output=True, text=True)
    ok, why = None, v.stderr[-200:]
    for ln in v.stdout.splitlines():
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if 'verified' in e and 'certificate' in e or ln.strip() in ('ACCEPT', 'REJECT'):
            ok, why = e.get('verified'), e.get('reason')
    if ok is None and v.stdout.strip():
        ok = v.stdout.strip().splitlines()[-1][:80]
    return dict(verified=ok, reason=why, wall=round(time.time() - t, 2), rc=v.returncode)


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v110_random_3lin as V110
    S, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = [('03281', 'w6', S / 'w6' / 'src' / '03281.cnf', S / 'w2019' / '03281.cert.json')]
    for m in json.loads(Path('experiments/results/y20-10-tseitin3-family/manifest.json').read_text()):
        srcs.append((m['name'], f"y20-10 n={m['n']}", S / 'y2010' / 'certs' / f"{m['name']}.cnf", S / 'y2010' / 'certs' / f"{m['name']}.cert.json"))
    rows = []
    for name, origin, p, tcert in srcs:
        raw = p.read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        c = V110.find(cnf, 3)
        row = dict(name=name, origin=origin, clauses=len(cnf), find_cpu=round(time.process_time() - t, 2), found=c is not None)
        if c is not None:
            (work / f'{name}.cnf').write_bytes(raw)
            cp = work / f'{name}.cert.json'
            gi = {tuple(g): i for i, g in enumerate(c['groups'])}         # V105 lists a vertex's groups as literal lists;
            verts = [[[gi[tuple(g)] for g in gs], local] for gs, local in c['vertices']]   # v1 wants group indices
            cp.write_text(json.dumps(dict(format='oracle-cert-1', kind='linear_modq', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                          q=c['q'], groups=c['groups'], vertices=verts, terms=c['terms'])))
            row.update(groups=len(c['groups']), vertices=len(c['vertices']), terms=len(c['terms']), lin_bytes=cp.stat().st_size,
                       v1=vrun('verifier/verify_certificate.py', cp))
        if tcert.exists():
            tc = json.loads(tcert.read_text())
            row['transcript'] = dict(kind=tc.get('kind'), bytes=tcert.stat().st_size,
                                     same_cnf=tc.get('cnf_sha256') == hashlib.sha256(raw).hexdigest())
            if row['transcript']['same_cnf']:
                tw = work / f't{name}'
                tw.mkdir(exist_ok=True)
                (tw / f'{name}.cnf').write_bytes(raw)
                (tw / f'{name}.cert.json').write_bytes(tcert.read_bytes())
                for k in ('proof', 'proof_file', 'lines_file'):
                    if isinstance(tc.get(k), str) and (tcert.parent / tc[k]).exists():
                        (tw / tc[k]).write_bytes((tcert.parent / tc[k]).read_bytes())
                row['transcript']['v11'] = vrun('verifier/verify_certificate_v11.py', tw / f'{name}.cert.json')
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
