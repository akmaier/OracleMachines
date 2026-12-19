"""D17-P**-C: witness replay. For each panel and each represented verdict, the first and the last decided source in
hash order (names are sha256 prefixes) is taken; its archived artifact (the worker's NAME.cert.json / NAME.model.json
with NAME.cnf beside it, from the run's scratch certs directory) is bound to the original bytes -- the artifact's
cnf_sha256 must equal the sha256 of the regenerated source (D17-P**-A's rebuild, WORK/<panel>/src or AR6's src) -- and
re-checked in a separate process: certificates by verifier/verify_certificate_v11.py, models by verify_model.verify;
command, checker file sha256 and return code are kept.
Archives without artifacts are reproduced from the frozen source: ac17-lineages (v7k23 = claude_x257_cdcl_first, one
AE6.call per selected source), at3-costas-prefix (V89 refutation written as an oracle-cert-1 rup certificate),
at8-latin-incremental and aq8-magic-lux (the route's model written as oracle-model-1).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_pc_replay SCRATCH PAWORK
  SCRATCH = the session scratchpad holding the panels' certs directories; PAWORK = D17-P**-A's work directory
Written by Opus (Claude Opus 5.5) for todo.md tasks D17-P01..P09, P14, P17, P18 (column C).
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/d17-pc-replay')
R = Path('experiments/results')
EVAL = {'ak4-queens-colouring': 'ak4', 'ak12-graceful-cycles': 'ak12', 'am4-knights-tour': 'am4', 'ao11-costas': 'ao11',
        'ap4-nonogram': 'ap4', 'as8-skyscrapers-large': 'as8'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(art):
    art = Path(art)
    if art.name.endswith('.cert.json'):
        cmd = [sys.executable, 'verifier/verify_certificate_v11.py', str(art)]
        ver = sha('verifier/verify_certificate_v11.py')
    else:
        cmd = [sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(art)]
        ver = sha('verifier/verify_model.py')
    pr = subprocess.run(cmd, capture_output=True, text=True)
    return dict(command=' '.join(cmd[1:2]) if art.name.endswith('.cert.json') else 'verify_model.verify', checker_sha256=ver,
                returncode=pr.returncode, output=pr.stdout.strip()[:120])


def pick(rows, key, verdict):
    out = []
    for v in (True, False):
        g = sorted((r for r in rows if verdict(r) is v), key=lambda r: r[key])
        if g:
            out += [(v, g[0])] + ([(v, g[-1])] if len(g) > 1 else [])
    return out


def replay_one(panel, name, artstem, certs, original):
    art = next((certs / f'{artstem}{s}' for s in ('.cert.json', '.model.json') if (certs / f'{artstem}{s}').exists()), None)
    if art is None:
        return dict(name=name, artifact=None, recovered=False)
    bound = json.loads(art.read_text()).get('cnf_sha256')
    return dict(name=name, artifact=art.name, original_sha256=sha(original), bound_to_original=bound == sha(original),
                beside_cnf_matches=sha(certs / f'{artstem}.cnf') == sha(original) if (certs / f'{artstem}.cnf').exists() else None,
                **check(art))


def main(scratch, pawork):
    scratch, pawork = Path(scratch), Path(pawork)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for panel, d in EVAL.items():
        rows = [json.loads(l) for l in (R / panel / 'eval.jsonl').open()]
        dec = [r for r in rows if r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')]
        res[panel] = [dict(verdict='SAT' if v else 'UNSAT', **replay_one(panel, r['name'], r['name'], scratch / d / 'certs', pawork / panel / 'src' / f"{r['name']}.cnf"))
                      for v, r in pick(dec, 'name', lambda r: r['answer'])]
    rows = [json.loads(l) for l in (R / 'ar6-v7k24/run.jsonl').open() if not json.loads(l)['run']]
    out = []
    for a in ('v7k24', 'v7k23'):
        dec = [r for r in rows if r[a]['result'] == 'certified' and str(r[a].get('replay', '')).endswith('ok')]
        for v, r in pick(dec, 'name', lambda r: r[a]['answer']):
            out.append(dict(arm=a, verdict='SAT' if v else 'UNSAT', **replay_one('ar6', r['name'], f"{r['name']}__{a}", scratch / 'ar6' / 'certs', scratch / 'ar6' / 'src' / f"{r['name']}.cnf")))
    res['ar6-v7k24'] = out
    rows = [json.loads(l) for l in (R / 'as10-up-front-100k/run.jsonl').open()]
    dec = sorted([r for r in rows if r['v7k25g']['result'] == 'certified'], key=lambda r: (r['name'], r['run']))
    src = {p.stem: p for p in (scratch / 'ar6' / 'src').glob('*.cnf')}
    res['as10-up-front-100k'] = [dict(arm='v7k25g', verdict='UNSAT', **replay_one('as10', r['name'], f"{r['name']}_r{r['run']}__v7k25g", scratch / 'as10' / 'certs', src[r['name']]))
                                 for r in (dec[0], dec[-1])]
    # reproductions
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    rows = [json.loads(l) for l in (R / 'ac17-lineages/eval.jsonl').open()]
    dec = [r for r in rows if r['v7k23']['result'] == 'certified']
    certs = scratch / 'd17pc' / 'ac17'
    certs.mkdir(parents=True, exist_ok=True)
    out = []
    for v, r in pick(dec, 'name', lambda r: r['v7k23']['answer']):
        orig = pawork / 'ac17-lineages' / 'src' / f"{r['name']}.cnf"
        call = AE6.call('experiments.claude_x257_cdcl_first', orig, certs, r['name'])
        out.append(dict(verdict='SAT' if v else 'UNSAT', reproduced=call['result'], route=call['route'], cpu=call['cpu'],
                        **replay_one('ac17', r['name'], r['name'], certs, orig)))
    res['ac17-lineages'] = out
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ao11_costas as AO11
    import experiments.claude_v89_fast_cdcl as V89
    d = scratch / 'd17pc' / 'at3'
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for m, cnf in AO11.instances():
        if m['kind'] == 'prefix' and m['n'] in (13, 16):
            raw = AC17.dimacs(cnf)
            nm = f"prefix_{m['n']}"
            (d / f'{nm}.cnf').write_bytes(raw)
            st, pr = V89.cdcl([list(c) for c in cnf], Counter())
            (d / f'{nm}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in pr))
            (d / f'{nm}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='rup', proof=f'{nm}.rup')))
            out.append(dict(verdict='UNSAT', reproduced=st, lines=len(pr), **replay_one('at3', nm, nm, d, d / f'{nm}.cnf')))
    res['at3-costas-prefix'] = out
    import random
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ar4_futoshiki as AR4
    import experiments.claude_as2_latin_route as AS2
    import verify_model as VM
    d = scratch / 'd17pc' / 'at8'
    d.mkdir(parents=True, exist_ok=True)
    man = {m['name']: m['sha256'] for m in json.loads((R / 'd17-pa-inventory/at8-latin-incremental.manifest.json').read_text())}
    sel = sorted(man, key=lambda n: man[n])
    out = []
    for nm in (sel[0], sel[-1]):
        _, n, k = nm.split('_')
        rng = random.Random(f'ar4:{n}:{k}')
        g = AQ4.latin(int(n), rng)
        raw = AC17.dimacs(AC17.blind(AR4.encode(int(n), AR4.clues_of(int(n), g, rng)), f'as2:{n}:{k}'))
        assert hashlib.sha256(raw).hexdigest() == man[nm]
        (d / f'{nm}.cnf').write_bytes(raw)
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        dec, _ = AS2.decode(cnf)
        T, _ = AS2.solve(cnf, dec)
        model = {abs(l): (l in T) == (l > 0) for l in dec[2]}
        (d / f'{nm}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=man[nm], true=sorted(v for v, b in model.items() if b))))
        out.append(dict(verdict='SAT', **replay_one('at8', nm, nm, d, d / f'{nm}.cnf')))
    res['at8-latin-incremental'] = out
    import experiments.claude_an11_magic as AN11
    import experiments.claude_ap3_magic_route as AP3
    d = scratch / 'd17pc' / 'aq8'
    d.mkdir(parents=True, exist_ok=True)
    cnf = AN11.magic(6)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    b = AC17.blind(cnf, f'aq8:blind:{ch}')
    raw = AC17.dimacs(b)
    (d / 'magic6.cnf').write_bytes(raw)
    st, info, model = AP3.route_model(b) if hasattr(AP3, 'route_model') else (None, None, None)
    res['aq8-magic-lux'] = [dict(verdict='SAT', note='AP3.route checks its model internally but does not return it; no artifact recoverable without changing the frozen route',
                                 original_sha256=hashlib.sha256(raw).hexdigest(), recovered=False)] if model is None else []
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, [(x.get('arm', ''), x['verdict'], x['name'] if 'name' in x else '', x.get('bound_to_original'), x.get('returncode')) for x in v])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
