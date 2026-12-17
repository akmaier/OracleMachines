"""AS10: AR10's front check measured rather than argued, threshold lowered to 100,000 clauses (v7k25g = v7k25f with
BIG = 100,000), paired against v7k23 on every panel source over 100,000 clauses: AQ6's sources over 100k (AR6's
WORK/src: AM4's 117,698-clause source and AP4's four 15 x 15 sources) and AQ8's blinded magic order 6 (AN11.magic(6),
seed 'aq8:blind:' + canonical hash). Three paired calls each (AE6.call, alternating order), v11 replay; the front
check's own CPU per source is measured in-process (UP on the parsed source). Prediction: only sources with a level-0
conflict change decision.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_as10_up_front_100k run SRCDIR WORK
  python3 -m experiments.claude_as10_up_front_100k one CNF TRUTH OUTDIR NAME   (v7k25g worker)
Written by Opus (Claude Opus 5.5) for todo.md task AS10.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/as10-up-front-100k')
ARMS = {'v7k25g': 'experiments.claude_as10_up_front_100k', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_ar10_up_front as AR10
    AR10.BIG = 100_000
    AR10.worker(cnf_path, truth, outdir, name)


def run(srcdir, work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_an11_magic as AN11
    import experiments.claude_ar10_up_front as AR10
    import experiments.claude_x207_replay_v8 as R
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    truth = {}
    for res in ('ap4-nonogram', 'am4-knights-tour', 'an11-magic'):
        p = Path(f'experiments/results/{res}/manifest.json')
        if p.exists():
            for m in json.loads(p.read_text()):
                truth[m['name']] = m['truth']
    srcs = sorted(p for p in Path(srcdir).glob('*.cnf') if (AR10.header_clauses(p) or 0) > 100_000)
    cnf = AN11.magic(6)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    p6 = work / 'magic6.cnf'
    p6.write_bytes(AC17.dimacs(AC17.blind(cnf, f'aq8:blind:{ch}')))
    srcs.append(p6)
    truth['magic6'] = True
    rows = []
    for k, p in enumerate(srcs):
        c = [tuple(x) for x in VM.read_dimacs(p.read_bytes())]
        t = time.process_time()
        hit = AR10.up_conflict(c)
        up = dict(conflict=hit, cpu=round(time.process_time() - t, 3), clauses=len(c))
        for j in range(3):
            row = dict(name=p.stem, truth=truth.get(p.stem), up=up, run=j)
            for a in (('v7k25g', 'v7k23') if (k + j) % 2 == 0 else ('v7k23', 'v7k25g')):
                nm = f'{p.stem}_r{j}__{a}'
                r = AE6.call(ARMS[a], p, certs, nm)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
                row[a] = r
            rows.append(row)
            print(json.dumps(row), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified' and str(r[a].get('replay', '')).endswith('ok')
    names = sorted({r['name'] for r in rows})
    s = dict(load=os.getloadavg(), sources=len(names),
             per_source={n: dict(clauses=next(r['up']['clauses'] for r in rows if r['name'] == n),
                                 up_conflict=next(r['up']['conflict'] for r in rows if r['name'] == n),
                                 up_cpu=next(r['up']['cpu'] for r in rows if r['name'] == n),
                                 **{a: sum(ok(r, a) for r in rows if r['name'] == n) for a in ARMS}) for n in names},
             changed=[n for n in names if sum(ok(r, 'v7k25g') for r in rows if r['name'] == n) != sum(ok(r, 'v7k23') for r in rows if r['name'] == n)],
             wrong=sum(ok(r, a) and r['truth'] is not None and {'model': True, 'cert': False}.get(str(r[a]['replay']).split(':')[0]) != r['truth'] for r in rows for a in ARMS))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
