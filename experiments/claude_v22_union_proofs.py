"""V22: proof-carrying audit of every UNSAT decision of the seventeenth union, under the deadline.

Sources: F114's UNSAT decisions, one per unique source hash (290), with the
step F114 used. Per source, a fresh process under V2's cold RLIMIT_CPU = 10 s
(from process start): imports, load, F114's route, then an original-clause
RUP proof, checked by V18's watched-literal checker:
  1. orientation proof (V25's pruned tree with V25's fast lists), if clash
     groups exist and every leaf closes;
  2. otherwise F45's DPLL prover on the whole source (one RUP line per failed
     decision path, ending with the empty clause).
Reported per F114 step: certified within the deadline, by which proof,
timeout stage, lines, CPU. A decision with no proof inside the deadline is
kept with its stage.

Run from the repository root: python3 -m experiments.claude_v22_union_proofs
Written by Opus (Claude Opus 5.5) for todo.md task V22.
"""
import time
T0 = time.process_time()
from collections import Counter
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path

import experiments.claude_v2_charged_proofs as V2

OUT = Path('experiments/results/claude-v22-union-proofs')
SOURCES = OUT / 'sources'


def attempt(name):
    V2.STATE.update(stage='import', cpu={}, mark=T0)
    resource.setrlimit(resource.RLIMIT_CPU, (V2.LIMIT, V2.LIMIT + 2))
    signal.signal(signal.SIGXCPU, V2.on_xcpu)
    import experiments.claude_f114_union as F114
    import experiments.claude_f45_rup_proofs as F45
    import experiments.claude_v18_fast_rup as V18
    import experiments.claude_v25_pruned_orientation as V25
    import experiments.cnf_two_center_router as R
    V2.stage('load')
    raw = json.loads((SOURCES / f'{name}.json').read_text())['raw']
    cnf = R.physical_normalize(raw, Counter())
    V2.stage('route')
    answer, _ = F114.route(raw, Counter())
    if answer is not False:
        V2.finish(dict(outcome='declined' if answer is None else 'wrong_sat'))
    V2.stage('orientation')
    proof, kind = None, None
    try:
        plus, minus, covs = V25.lists(cnf)
        if any(plus):
            proof, _ = V25.pruned_proof(cnf, plus, minus, covs)
            kind = 'orientation' if proof is not None else None
    except Exception:
        proof = None
    if proof is None:
        V2.stage('dpll_proof')
        proof = F45.prove([tuple(c) for c in cnf])
        kind = 'dpll'
        if proof is None:
            V2.finish(dict(outcome='no_proof'))
    V2.stage('check')
    ok, _ = V18.check([tuple(c) for c in cnf], [tuple(c) for c in proof])
    V2.finish(dict(outcome='certified' if ok else 'rejected', proof=kind, lines=len(proof)))


def prepare():
    import experiments.claude_f114_union as F114
    rows = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new'] and not r['truth']:
                rows.setdefault(r['sha256'], r)
    SOURCES.mkdir(parents=True, exist_ok=True)
    out = {}
    for x in F114.inputs():
        r = rows.get(x['sha256'])
        if r and r['name'] == x['name'] and x['name'] not in out:
            (SOURCES / f'{x["name"]}.json').write_text(json.dumps(dict(raw=[list(c) for c in x['raw']])))
            out[x['name']] = dict(panel=x['panel'], step=r['new_step'])
    return out


def main():
    src = prepare()
    rows = []
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for name, x in src.items():
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_v22_union_proofs', '--attempt', name],
                               capture_output=True, text=True, timeout=120)
            out = [l for l in p.stdout.splitlines() if l.startswith('{')]
            r = json.loads(out[-1]) if out else dict(outcome=f'crashed:rc={p.returncode}', stderr=p.stderr[-300:])
            r.update(name=name, **x)
            rows.append(r)
            log.write(json.dumps(r) + '\n')
            log.flush()
            print(json.dumps({k: r.get(k) for k in ('name', 'step', 'outcome', 'proof', 'cpu_total', 'lines')}),
                  flush=True)
    s = Counter()
    for r in rows:
        s[f'{r["step"]}|sources'] += 1
        s[f'{r["step"]}|{r["outcome"]}' + (f'|{r["proof"]}' if r.get('proof') else '')] += 1
        s[r['outcome']] += 1
    s['sources'] = len(rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(sorted(s.items())), rows=rows), indent=1))
    print(json.dumps(dict(sorted(s.items())), indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        attempt(sys.argv[sys.argv.index('--attempt') + 1])
    else:
        main()
