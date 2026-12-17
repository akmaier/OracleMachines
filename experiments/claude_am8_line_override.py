"""AM8: AK8's coverage gap -- with per-clause literal-order overrides (verify_capacity_lines.py's optional
'pigeon_override' / 'local_override'), every AJ9 corpus certificate whose clauses are source clauses becomes
expressible as oracle-cert-4L, with v5's verdict on all; speed on o5_64 / W6 02870 kept (no overrides needed there).
Producer: source lines indexed by literal set (first line per set); a clause whose literal set is no source line makes
the certificate inexpressible (then v5 must reject it -- counted); a clause whose order differs from its line's gets an
override with the certificate's own list.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am8_line_override AK8_WORK
Written by Opus (Claude Opus 5.5) for todo.md task AM8.
"""
from collections import Counter
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_capacity_lines as VL      # noqa: E402
import verify_certificate_v5 as V5      # noqa: E402

OUT = Path('experiments/results/am8-line-override')


def produce(raw, cert):
    lines = VL.body_lines(raw)
    if lines is None:
        return None, 'layout', 0
    pos = {}
    for i, ln in enumerate(lines):
        if ln and ln != b'0':
            pos.setdefault(frozenset(map(int, ln.split()[:-1])), (i, list(map(int, ln.split()))[:-1]))
    n_ov = 0

    def place(cl):
        nonlocal n_ov
        hit = pos.get(frozenset(cl))
        if hit is None:
            return None, None
        i, line = hit
        if list(cl) == line:
            return i, None
        n_ov += 1
        return i, list(cl)
    pl, po = [], {}
    for k, p in enumerate(cert.get('pigeons', [])):
        i, ov = place(p)
        if i is None:
            return None, 'pigeon not a source clause', n_ov
        pl.append(i)
        if ov is not None:
            po[str(k)] = ov
    holes = []
    for h in cert.get('holes', []):
        h2 = {k: v for k, v in h.items() if k != 'local'}
        if 'local' in h:
            ll, ho = [], {}
            for k, cl in enumerate(h['local'] or []):
                i, ov = place(cl)
                if i is None:
                    return None, 'local clause not a source clause', n_ov
                ll.append(i)
                if ov is not None:
                    ho[str(k)] = ov
            h2['local_lines'] = ll
            if ho:
                h2['local_override'] = ho
        holes.append(h2)
    c = {k: v for k, v in cert.items() if k not in ('pigeons', 'holes', 'format')}
    out = dict(c, format='oracle-cert-4L', pigeon_lines=pl, holes=holes)
    if po:
        out['pigeon_override'] = po
    return out, None, n_ov


def one(path):
    p = Path(path)
    cert = json.loads(p.read_text())
    raw = p.with_name(p.name[:-len('.cert.json')] + '.cnf').read_bytes()
    try:
        v5 = bool(V5.verify(p)[0])
    except Exception:                         # noqa: BLE001
        v5 = False
    if cert.get('format') != 'oracle-cert-4' or cert.get('kind') != 'capacity_hall':
        return dict(cert=str(path), v5=v5, converted=False, why='not 4')
    L, why, n_ov = produce(raw, cert)
    row = dict(cert=str(path), v5=v5, converted=L is not None, why=why, overrides=n_ov)
    if L is not None:
        row['new'] = bool(VL.check(raw, L)[0]) if hashlib.sha256(raw).hexdigest() == L.get('cnf_sha256') else False
        row['equal'] = row['new'] == v5
    return row


def main(work):
    import experiments.claude_ak8_line_capacity as AK8
    OUT.mkdir(parents=True, exist_ok=True)
    corpus = [json.loads(l)['cert'] for l in open('experiments/results/aj9-v4-fast/corpus.jsonl')]
    corpus = [c for c in corpus if Path(c).exists()]
    with Pool(3) as pool:
        rows = pool.map(one, corpus, chunksize=4)
    conv = [r for r in rows if r['converted']]
    nc = [r for r in rows if not r['converted']]
    s = dict(corpus=len(rows), converted=len(conv), equal=sum(r['equal'] for r in conv),
             with_overrides=sum(r['overrides'] > 0 for r in conv), overrides_total=sum(r['overrides'] for r in conv),
             not_converted=dict(Counter(r['why'] for r in nc)), not_converted_v5_accepts=sum(r['v5'] for r in nc))
    d = Path(work)
    big = {}
    for name in ('o5_64', 'w6_02870'):
        big[name] = dict(v5=AK8.cli('verifier/verify_certificate_v5.py', str(d / f'{name}.cert.json')),
                         new=AK8.cli('verifier/verify_capacity_lines.py', str(d / f'{name}_4L.cert.json')))
        big[name]['ratio'] = round(big[name]['v5'][1] / big[name]['new'][1], 2)
    s['large'] = big
    s['load'] = os.getloadavg()
    (OUT / 'corpus.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
