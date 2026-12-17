"""AK8: line-referenced capacity certificates (verifier/verify_capacity_lines.py, oracle-cert-4L) vs v5 -- equal
verdicts on AJ9's corpus, CPU on o5_64 and W6 02870.

Producer (not timed): for an oracle-cert-4 capacity_hall certificate whose source meets the layout condition, every
pigeon and local clause is looked up as the exact literal list of a body line (first such line); the 4L certificate
names those lines. A certificate with a clause that is no body line verbatim (literal order, duplicates, a clause not
in the source) is not converted (counted). Since the expansion then reproduces the original lists exactly, the 4L
verdict must equal v5's verdict on the original certificate.
Equivalence: every AJ9 corpus certificate (experiments/results/aj9-v4-fast/corpus.jsonl), v5 in-process on the
original vs the new verifier in-process on the 4L form. Line-field mutations on o5_64's 4L certificate (expected
verdict = v5 on the expanded mutated certificate, or REJECT when the expansion is impossible): a local line pointing
at another clause, a line out of range, a bool, a pigeon line swapped with a local line, a dropped local line.
CPU: o5_64 and W6 02870 through both CLIs (separate processes, user + system of the child), best of 3.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak8_line_capacity WORK
Written by Opus (Claude Opus 5.5) for todo.md task AK8.
"""
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_capacity_lines as VL       # noqa: E402
import verify_certificate_v5 as V5       # noqa: E402

OUT = Path('experiments/results/ak8-line-capacity')


def produce(raw, cert):
    lines = VL.body_lines(raw)
    if lines is None:
        return None, 'layout'
    pos = {}
    for i, ln in enumerate(lines):
        if ln and ln != b'0':
            pos.setdefault(tuple(map(int, ln.split()))[:-1], i)
    find = lambda cl: pos.get(tuple(cl))
    pl = [find(p) for p in cert.get('pigeons', [])]
    if any(x is None for x in pl):
        return None, 'pigeon not a line'
    holes = []
    for h in cert.get('holes', []):
        h2 = {k: v for k, v in h.items() if k != 'local'}
        if 'local' in h:
            ll = [find(cl) for cl in h['local'] or []]
            if any(x is None for x in ll):
                return None, 'local clause not a line'
            h2['local_lines'] = ll
        holes.append(h2)
    c = {k: v for k, v in cert.items() if k not in ('pigeons', 'holes', 'format')}
    return dict(c, format='oracle-cert-4L', pigeon_lines=pl, holes=holes), None


def one(path):
    p = Path(path)
    cert = json.loads(p.read_text())
    raw = p.with_name(p.name[:-len('.cert.json')] + '.cnf').read_bytes()
    t = time.process_time()
    try:
        v5 = V5.verify(p)
    except Exception as e:                       # noqa: BLE001
        v5 = (False, f'error {type(e).__name__}')
    c5 = time.process_time() - t
    L, why = produce(raw, cert) if cert.get('format') == 'oracle-cert-4' and cert.get('kind') == 'capacity_hall' else (None, 'not 4')
    row = dict(cert=str(path), v5=bool(v5[0]), v5_cpu=round(c5, 3), converted=L is not None, why=why)
    if L is not None:
        if hashlib.sha256(raw).hexdigest() != L.get('cnf_sha256'):
            row['new'] = False                   # the 4L verifier would reject the hash, as v5 does
        else:
            t = time.process_time()
            ok, _ = VL.check(raw, L)
            row['new'] = bool(ok)
            row['new_cpu'] = round(time.process_time() - t, 3)
        row['equal'] = row['new'] == row['v5']
    return row


def cli(v, path):
    best = None
    for _ in range(3):
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        p = subprocess.run([sys.executable, v, str(path)], capture_output=True, text=True)
        r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        c = r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime
        best = c if best is None or c < best else best
    return p.stdout.strip().splitlines()[0][:80], round(best, 3)


def mutants(raw, L):
    lines = VL.body_lines(raw)
    out = []
    m = json.loads(json.dumps(L)); h = next(h for h in m['holes'] if h.get('local_lines')); h['local_lines'][0] = (h['local_lines'][0] + 1) % len(lines)
    out.append(('local_other_clause', m))
    m = json.loads(json.dumps(L)); h = next(h for h in m['holes'] if h.get('local_lines')); h['local_lines'][0] = 10 ** 9
    out.append(('local_out_of_range', m))
    m = json.loads(json.dumps(L)); h = next(h for h in m['holes'] if h.get('local_lines')); h['local_lines'][0] = True
    out.append(('local_bool', m))
    m = json.loads(json.dumps(L)); h = next(h for h in m['holes'] if h.get('local_lines')); m['pigeon_lines'][0], h['local_lines'][0] = h['local_lines'][0], m['pigeon_lines'][0]
    out.append(('pigeon_local_swapped', m))
    m = json.loads(json.dumps(L)); h = next(h for h in m['holes'] if h.get('local_lines') and 'proof' in h); h['local_lines'] = h['local_lines'][:-1]
    out.append(('proof_local_dropped', m))
    m = json.loads(json.dumps(L)); h = next(h for h in m['holes'] if h.get('local_lines') and 'ref' in h); h['local_lines'] = h['local_lines'][:-1]
    out.append(('ref_local_dropped', m))
    return out


def expand(raw, L):
    lines = VL.body_lines(raw)
    get = lambda i: list(map(int, lines[i].split()))[:-1]
    try:
        c = {k: v for k, v in L.items() if k not in ('pigeon_lines', 'holes', 'format')}
        if any(not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(lines) for i in L['pigeon_lines']):
            return None
        holes = []
        for h in L['holes']:
            h2 = {k: v for k, v in h.items() if k != 'local_lines'}
            if 'local_lines' in h:
                if any(not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(lines) for i in h['local_lines']):
                    return None
                h2['local'] = [get(i) for i in h['local_lines']]
            holes.append(h2)
        return dict(c, format='oracle-cert-4', pigeons=[get(i) for i in L['pigeon_lines']], holes=holes)
    except (KeyError, TypeError):
        return None


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    corpus = [json.loads(l)['cert'] for l in open('experiments/results/aj9-v4-fast/corpus.jsonl')]
    corpus = [c for c in corpus if Path(c).exists()]
    with Pool(3) as pool:
        rows = pool.map(one, corpus, chunksize=4)
    conv = [r for r in rows if r['converted']]
    summ = dict(corpus=len(rows), converted=len(conv), not_converted=dict(__import__('collections').Counter(r['why'] for r in rows if not r['converted'])),
                equal=sum(r['equal'] for r in conv), accept=sum(r['v5'] for r in conv), reject=sum(not r['v5'] for r in conv))
    print(json.dumps(summ), flush=True)
    # mutations and CPU on the large certificates
    big = {}
    for name in ('o5_64', 'w6_02870'):
        src = Path(os.environ['AJ9_LARGE']) / name
        raw = Path(str(src) + '.cnf').read_bytes()
        cert = json.loads(Path(str(src) + '.cert.json').read_text())
        L, why = produce(raw, cert)
        base = d / name
        Path(str(base) + '.cnf').write_bytes(raw)
        Path(str(base) + '.cert.json').write_text(json.dumps(cert))
        Path(str(base) + '_4L.cnf').write_bytes(raw)
        Path(str(base) + '_4L.cert.json').write_text(json.dumps(L))
        b = dict(v5=cli('verifier/verify_certificate_v5.py', str(base) + '.cert.json'),
                 new=cli('verifier/verify_capacity_lines.py', str(base) + '_4L.cert.json'),
                 cert_bytes=Path(str(base) + '.cert.json').stat().st_size, cert4L_bytes=Path(str(base) + '_4L.cert.json').stat().st_size)
        b['ratio'] = round(b['v5'][1] / b['new'][1], 2)
        big[name] = b
        print(name, json.dumps(b), flush=True)
        if name == 'o5_64':
            mut = {}
            for kind, M in mutants(raw, L):
                got = VL.check(raw, M)
                E = expand(raw, M)
                if E is None:
                    want = (False, 'expansion impossible')
                else:
                    p = d / f'mut_{kind}'
                    Path(str(p) + '.cnf').write_bytes(raw)
                    Path(str(p) + '.cert.json').write_text(json.dumps(E))
                    want = V5.verify(Path(str(p) + '.cert.json'))
                mut[kind] = dict(new=[bool(got[0]), got[1]], expected=[bool(want[0]), want[1]], equal=bool(got[0]) == bool(want[0]))
                print(kind, mut[kind], flush=True)
            summ['mutations'] = mut
    summ['large'] = big
    summ['load'] = os.getloadavg()
    (OUT / 'corpus.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
