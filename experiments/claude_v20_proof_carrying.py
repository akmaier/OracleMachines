"""V20: V18's proof-carrying arm on every F114 split refutation and F113's six sources.

Sources: every F114 input decided UNSAT by f16_split (218 presentations,
deduplicated by hash), plus F113's six (three of them F114's structured
unknowns). Per source, V18's attempt in a fresh process under V2's cold
RLIMIT_CPU = 10 s: imports, load, F114 route, orientation lists, proof build
(fast engine; cover split for leaves UP does not refute), write, watched-
literal check. For sources the route does not decide within the deadline
(the three unknowns), a second arm skips the route: orientation proof and
check only. Reported by family and g: certified, stage of any timeout,
leaves closed by cover split, leaves that do not close, lines, check CPU.

Run from the repository root: python3 -m experiments.claude_v20_proof_carrying
Written by Opus (Claude Opus 5.5) for todo.md task V20.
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

OUT = Path('experiments/results/claude-v20-proof-carrying')
SOURCES = OUT / 'sources'            # one JSON file per source (not committed; rebuilt by prepare())


def load(name):
    from collections import Counter as C
    import experiments.cnf_two_center_router as R
    raw = json.loads((SOURCES / f'{name}.json').read_text())['raw']
    return raw, R.physical_normalize(raw, C())


def attempt(name, with_route):
    V2.STATE.update(stage='import', cpu={}, mark=T0)
    resource.setrlimit(resource.RLIMIT_CPU, (V2.LIMIT, V2.LIMIT + 2))
    signal.signal(signal.SIGXCPU, V2.on_xcpu)
    import experiments.claude_f114_union as F114
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f67_pruned_certificates as F67
    import experiments.claude_v15_pr_export as V15
    import experiments.claude_v18_fast_rup as V18
    V2.stage('load')
    raw, cnf = load(name)
    if with_route:
        V2.stage('route')
        answer, _ = F114.route(raw, Counter())
        if answer is not False:
            V2.finish(dict(outcome='declined' if answer is None else 'wrong_sat'))
    V2.stage('lists')
    plus, minus = V15.orientation_lists(cnf)
    with F42.both_sides():
        covs = F67.structure(cnf)[2]
    V2.stage('build')
    V15.orientation_proof.closed = []
    proof, bad = V18.build_fast(cnf, plus, minus, covs)
    if proof is None:
        V2.finish(dict(outcome='leaf_not_closed', leaf=bad))
    closed = list(V15.orientation_proof.closed)
    V2.stage('check')
    ok, why = V18.check([tuple(c) for c in cnf], proof)
    V2.finish(dict(outcome='certified' if ok else f'rejected:{why}', lines=len(proof), groups=len(plus),
                   closed_by_cover_split=len(closed)))


def prepare():
    import experiments.claude_f114_union as F114
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f102_dense_third_family as F102
    rows = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['new'] and not r['truth'] and r['new_step'] == 'f16_split':
                rows.setdefault(r['sha256'], r)
    src = {}
    for x in F114.inputs():
        if x['sha256'] in rows and x['name'] not in src:
            src[x['name']] = dict(panel=x['panel'], sha256=x['sha256'], raw=[list(c) for c in x['raw']])
    for x in [x for m in (F80, F102) for x in m.inputs()]:
        if x['name'] in ('f2_g8_19', 'f2_g8_20', 'f3d_g8_7', 'f3d_g8_13', 'f3d_g8_23', 'f3d_g8_25') \
                and x['name'] not in src:
            src[x['name']] = dict(panel='f113', sha256=x['sha256'], raw=[list(c) for c in x['raw']])
    SOURCES.mkdir(parents=True, exist_ok=True)
    for name, x in src.items():
        (SOURCES / f'{name}.json').write_text(json.dumps(x))
    return src


def run_one(name, with_route):
    p = subprocess.run([sys.executable, '-m', 'experiments.claude_v20_proof_carrying', '--attempt', name,
                        'route' if with_route else 'proof_only'], capture_output=True, text=True, timeout=120)
    lines = [l for l in p.stdout.splitlines() if l.startswith('{')]
    return json.loads(lines[-1]) if lines else dict(outcome=f'crashed:rc={p.returncode}', stderr=p.stderr[-300:])


def main():
    src = prepare()
    rows = []
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for name, x in src.items():
            r = run_one(name, True)
            r.update(name=name, panel=x['panel'], arm='route+proof')
            if r['outcome'] != 'certified' and x['panel'] == 'f113':
                q = run_one(name, False)
                q.update(name=name, panel=x['panel'], arm='proof_only')
                r['proof_only'] = q
            rows.append(r)
            log.write(json.dumps(r) + '\n')
            log.flush()
            print(json.dumps({k: r.get(k) for k in ('name', 'panel', 'outcome', 'cpu_total', 'lines',
                                                    'closed_by_cover_split', 'proof_only')}), flush=True)
    s = Counter()
    for r in rows:
        s[f'{r["panel"]}|sources'] += 1
        s[f'{r["panel"]}|{r["outcome"].split(":")[0]}'] += 1
        s['sources'] += 1
        s[r['outcome'].split(':')[0]] += 1
        s['with_cover_split'] += bool(r.get('closed_by_cover_split'))
        if 'proof_only' in r:
            s[f'proof_only|{r["proof_only"]["outcome"].split(":")[0]}'] += 1
    cert = [r for r in rows if r['outcome'] == 'certified']
    s['max_total_cpu_certified'] = max(r['cpu_total'] for r in cert) if cert else None
    s['max_lines'] = max((r.get('lines', 0) for r in rows), default=0)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(sorted(s.items())), rows=rows), indent=1))
    print(json.dumps(dict(sorted(s.items())), indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        i = sys.argv.index('--attempt')
        attempt(sys.argv[i + 1], sys.argv[i + 2] == 'route')
    else:
        main()
