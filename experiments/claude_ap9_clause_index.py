"""AP9: AM8's 11 layout-failing corpus sources made expressible by clause-index mode (verify_capacity_lines.py,
'index_mode': 'clauses': numbers name clauses as verify_certificate.read_dimacs reads the source; no layout condition).
Producer: clauses indexed by literal set (first clause per set), overrides where the literal order differs (as AM8).
Checks: v5's verdict on all 11 (and, as a regression, on every corpus certificate in clause-index mode), and the large
certificates' CPU in clause-index mode against line mode and v5.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap9_clause_index AK8_WORK
Written by Opus (Claude Opus 5.5) for todo.md task AP9.
"""
from collections import Counter
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys

sys.path.insert(0, 'verifier')
import verify_capacity_lines as VL      # noqa: E402
import verify_certificate as V1         # noqa: E402
import verify_certificate_v5 as V5      # noqa: E402

OUT = Path('experiments/results/ap9-clause-index')


def produce(path, cert):
    clauses = V1.read_dimacs(path)
    pos = {}
    for i, c in enumerate(clauses):
        if c:
            pos.setdefault(frozenset(c), (i, list(c)))

    def place(cl):
        hit = pos.get(frozenset(cl))
        if hit is None:
            return None, None
        i, c = hit
        return i, (None if list(cl) == c else list(cl))
    pl, po = [], {}
    for k, p in enumerate(cert.get('pigeons', [])):
        i, ov = place(p)
        if i is None:
            return None, 'pigeon not a source clause'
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
                    return None, 'local clause not a source clause'
                ll.append(i)
                if ov is not None:
                    ho[str(k)] = ov
            h2['local_lines'] = ll
            if ho:
                h2['local_override'] = ho
        holes.append(h2)
    out = dict({k: v for k, v in cert.items() if k not in ('pigeons', 'holes', 'format')}, format='oracle-cert-4L', index_mode='clauses',
               pigeon_lines=pl, holes=holes)
    if po:
        out['pigeon_override'] = po
    return out, None


def one(path):
    p = Path(path)
    cert = json.loads(p.read_text())
    cnf = p.with_name(p.name[:-len('.cert.json')] + '.cnf')
    raw = cnf.read_bytes()
    try:
        v5 = bool(V5.verify(p)[0])
    except Exception:                                     # noqa: BLE001
        v5 = False
    if cert.get('format') != 'oracle-cert-4' or cert.get('kind') != 'capacity_hall':
        return dict(cert=str(path), v5=v5, converted=False, why='not 4', layout_ok=VL.body_lines(raw) is not None)
    L, why = produce(cnf, cert)
    row = dict(cert=str(path), v5=v5, converted=L is not None, why=why, layout_ok=VL.body_lines(raw) is not None)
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
    bad_layout = [r for r in rows if not r['layout_ok']]
    s = dict(corpus=len(rows), converted=sum(r['converted'] for r in rows), equal=sum(r.get('equal', False) for r in rows),
             not_converted=dict(Counter(r['why'] for r in rows if not r['converted'])),
             layout_failing=len(bad_layout), layout_failing_converted=sum(r['converted'] for r in bad_layout),
             layout_failing_equal=sum(r.get('equal', False) for r in bad_layout), layout_failing_v5_accepts=sum(r['v5'] for r in bad_layout))
    big = {}
    for name in ('o5_64', 'w6_02870'):
        base = Path(work) / name
        cert = json.loads(Path(str(base) + '.cert.json').read_text())
        L, _ = produce(Path(str(base) + '.cnf'), cert)
        Path(str(base) + '_4C.cnf').write_bytes(Path(str(base) + '.cnf').read_bytes())
        Path(str(base) + '_4C.cert.json').write_text(json.dumps(L))
        big[name] = dict(v5=AK8.cli('verifier/verify_certificate_v5.py', str(base) + '.cert.json'),
                         lines_mode=AK8.cli('verifier/verify_capacity_lines.py', str(base) + '_4L.cert.json'),
                         clause_mode=AK8.cli('verifier/verify_capacity_lines.py', str(base) + '_4C.cert.json'))
    s['large'] = big
    s['load'] = os.getloadavg()
    (OUT / 'corpus.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
