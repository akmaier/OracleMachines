"""X70: anatomy of W6's 44 sources open after X59 (both arms of X59's paired run).

Per source (bytes unchanged), in fresh processes:
  structure  clauses, variables, clause-length profile; X57 sat-shape, X56 P0,
             X47 pre-filter, X60 shape classes (count, or the decline stage)
  routes     without the 10 s clock, each in its own cold process with
             RLIMIT_CPU = LONG (120 s):
               pair   X53 pair -> any (SAT side; only if sat-shaped)
               shape  X66 classes + counter choice + trim (UNSAT side;
                      only if the pre-filter passes), v4-checked
               cdcl   V89 CDCL; a SAT model is checked by verify_model, an
                      UNSAT trace by the standalone verifier (kind rup)
Blocker: the first route that decides the source and its CPU, or 'none in
120 s'. Groups by family name and truth.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x70_open_anatomy W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X70.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x70-open-anatomy')
LONG = 120


def probe(cnf_path):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_x47_prefiltered_construct as X47
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x57_pair_first_route as X57
    import experiments.claude_x60_shape_classes as X60
    cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    lens = Counter(len(c) for c in cnf)
    out = dict(clauses=len(cnf), variables=len({abs(l) for c in cnf for l in c}),
               lengths=dict(sorted(lens.items())[:8]), sat_shape=X57.sat_shape(cnf), p0=X56.p0(cnf)[0])
    try:
        out['prefilter'] = X47.prefilter(cnf)
    except Exception as e:
        out['prefilter'] = (False, repr(e)[:60])
    try:
        fam, holes = X60.holes_of(cnf)
        import verify_certificate_v4 as V4
        out['m'], out['holes'] = len(fam), len(holes)
        out['shape_classes'] = len({V4.canon_signed(h['lits'], h['local']) for h in holes}) if holes else 0
    except Exception as e:
        out['shape_classes'] = repr(e)[:60]
    print(json.dumps(out), flush=True)


def route(kind, cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (LONG, LONG + 1))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    name = Path(cnf_path).stem + '__' + kind
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    t0 = time.process_time()
    res = dict(route=kind)
    if kind == 'pair':
        import random
        import experiments.claude_x53_pair_first_revise as X53
        model = None
        for mode in ('pair', 'any'):
            X53.SEED_MODE = mode
            model = X53.solve(cnf, Counter(), random.Random(70))
            if model is not None:
                break
        if model is not None:
            p = Path(outdir) / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
            res.update(answer='SAT', checked=VM.verify(p)[0])
    elif kind == 'shape':
        import experiments.claude_x66_classes_tree_trim as X66
        import verify_certificate_v4 as V4
        cert, info = X66.construct(cnf)
        res['info'] = {k: v for k, v in info.items() if k in ('stage', 'classes', 'proof_lines')}
        if cert is not None:
            p = Path(outdir) / f'{name}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
            res.update(answer='UNSAT', checked=V4.verify(p)[0])
    else:
        import experiments.claude_v89_fast_cdcl as V89
        import verify_certificate as VC
        st, out = V89.cdcl(cnf, Counter())
        if st == 'SAT':
            p = Path(outdir) / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in out.items() if b))))
            res.update(answer='SAT', checked=VM.verify(p)[0])
        elif st == 'UNSAT':
            (Path(outdir) / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in out))
            p = Path(outdir) / f'{name}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'{name}.rup')))
            res.update(answer='UNSAT', checked=VC.verify(p)[0], lines=len(out))
    res['cpu'] = round(time.process_time() - t0, 2)
    print(json.dumps(res), flush=True)


def sub(args):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x70_open_anatomy', *args], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-200:])


def main(w6dir):
    OUT.mkdir(parents=True, exist_ok=True)
    od = Path(w6dir) / 'certs_x70'
    od.mkdir(exist_ok=True)
    src = {s['id']: s for s in json.loads((Path(w6dir) / 'sources.json').read_text())}
    x59 = [json.loads(l) for l in open('experiments/results/x59-combined-policy/run.jsonl')]
    ids = [r['id'] for r in x59 if r['x59']['result'] != 'certified' and r['x1']['result'] != 'certified']

    def one(sid):
        p = str(Path(w6dir) / 'src' / f'{sid}.cnf')
        row = dict(id=sid, name=src[sid]['aliases'][0]['name'], truth=src[sid]['truth'], structure=sub(['probe', p]))
        st = row['structure']
        row['routes'] = {}
        if st.get('sat_shape'):
            row['routes']['pair'] = sub(['route', 'pair', p, str(od)])
        if st.get('prefilter', [False])[0]:
            row['routes']['shape'] = sub(['route', 'shape', p, str(od)])
        row['routes']['cdcl'] = sub(['route', 'cdcl', p, str(od)])
        dec = [(k, v['cpu']) for k, v in row['routes'].items() if v.get('checked')]
        row['decided_by'] = min(dec, key=lambda x: x[1]) if dec else None
        print(json.dumps(dict(name=row['name'], truth=row['truth'], decided_by=row['decided_by'])), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, ids))
    fam = lambda r: r['name'].rsplit('_', 1)[0]
    blk = lambda r: ('decided:' + r['decided_by'][0] + (' <=30s' if r['decided_by'][1] <= 30 else ' 30-120s')) if r['decided_by'] else 'none in 120 s'
    s = dict(n=len(rows), by_truth=dict(Counter(str(r['truth']) for r in rows)), by_blocker=dict(Counter(blk(r) for r in rows)),
             families={f'{fam(r)}|{r["truth"]}|{blk(r)}': 1 for r in rows},
             wrong=sum(1 for r in rows for v in r['routes'].values()
                       if v.get('checked') and ((v.get('answer') == 'SAT') != (r['truth'] is True)) and r['truth'] is not None))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'probe':
        probe(sys.argv[2])
    elif sys.argv[1] == 'route':
        route(*sys.argv[2:5])
    else:
        main(sys.argv[1])
