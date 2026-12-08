"""V2: charge proof production and checking to the source, under one cold 10 s CPU deadline.

For each of F111's 33 sources (F107's family-3 inputs and f2_g7_29), a fresh
Python process gets RLIMIT_CPU = 10 s, counted from process start, so
imports are charged too. Two arms, each in its own process:
  * split -- F114's frozen route; if it answers UNSAT, emit F85's
    class-representative certificate in F111's compact form (F85.make under
    F42.both_sides(), `covers` dropped, written to disk), then reload the file
    and check it with F111.compact_check;
  * rup -- an original-clause proof: F45's DPLL prover writes a RUP proof
    over the source's own clauses, then F45's independent checker replays it
    from the file.
When the limit fires (SIGXCPU) the process records the stage it was in.
Recorded per attempt: outcome (certified / timeout:<stage> / declined /
rejected), CPU per stage, peak RSS, proof bytes, and the stand-alone check
command for any proof written. Failed attempts are kept.
Order: cheapest, median and most expensive F111 check, then f2_g7_29, then
the rest.

Run from the repository root:  python3 -m experiments.claude_v2_charged_proofs
Check one saved proof:          python3 -m experiments.claude_v2_charged_proofs --check <arm> <name>
Written by Opus (Claude Opus 5.5) for todo.md task V2.
"""
import time
T0 = time.process_time()                          # charged from process start
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path

OUT = Path('experiments/results/claude-v2-charged-proofs')
SOURCES = OUT / 'sources.json'
LIMIT = 10
STATE = {'stage': 'import', 'cpu': {}, 'mark': T0}


def stage(name):
    now = time.process_time()
    STATE['cpu'][STATE['stage']] = round(now - STATE['mark'], 3)
    STATE['stage'], STATE['mark'] = name, now


def finish(result):
    stage('done')
    result.update(cpu_by_stage=STATE['cpu'], cpu_total=round(time.process_time(), 3),
                  peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(result), flush=True)
    sys.stdout.flush()
    raise SystemExit(0)


def on_xcpu(signum, frame):
    finish(dict(outcome=f'timeout:{STATE["stage"]}'))


def load(name):
    from collections import Counter
    import experiments.cnf_two_center_router as R
    raw = json.loads(SOURCES.read_text())[name]['raw']
    return raw, R.physical_normalize(raw, Counter())


def proof_path(arm, name):
    return OUT / 'proofs' / f'{name}.{arm}.json'


def check_saved(arm, name, raw_cnf=None):
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f45_rup_proofs as F45
    import experiments.claude_f111_compact_certificates as F111
    cnf = raw_cnf if raw_cnf is not None else load(name)[1]
    data = json.loads(proof_path(arm, name).read_text())
    if arm == 'split':
        with F42.both_sides():
            return F111.compact_check(cnf, data)
    ok = F45.check(cnf, [tuple(c) for c in data])
    return ok, 'accepted' if ok else 'rejected'


def attempt(arm, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 2))
    signal.signal(signal.SIGXCPU, on_xcpu)
    from collections import Counter
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f45_rup_proofs as F45
    import experiments.claude_f85_class_certificates as F85
    import experiments.claude_f114_union as F114
    stage('load')
    raw, cnf = load(name)
    proof_path(arm, name).parent.mkdir(parents=True, exist_ok=True)
    if arm == 'split':
        stage('route')
        answer, _ = F114.route(raw, Counter())
        if answer is not False:
            finish(dict(outcome='declined' if answer is None else 'wrong_sat'))
        stage('emit')
        with F42.both_sides():
            cert = F85.make(cnf)
        if cert is None:
            finish(dict(outcome='no_certificate'))
        data = {k: v for k, v in cert.items() if k != 'covers'}
    else:
        stage('emit')
        data = [list(c) for c in F45.prove(cnf)]
    stage('write')
    proof_path(arm, name).write_text(json.dumps(data))
    size = proof_path(arm, name).stat().st_size
    stage('check')
    ok, why = check_saved(arm, name, cnf)
    finish(dict(outcome='certified' if ok else f'rejected:{why}', proof_bytes=size,
                check_command=f'python3 -m experiments.claude_v2_charged_proofs --check {arm} {name}'))


def prepare():
    """The 33 sources (from F107's certificate list, raw clauses from F114's inputs) and the run order."""
    import experiments.claude_f114_union as F114
    names = [c['name'] for c in json.loads(Path('experiments/results/claude-f107-family3-certificates/'
                                                'certificates.json').read_text())]
    f111 = {r['name']: r for r in json.loads(Path('experiments/results/claude-f111-compact-certificates/'
                                                  'run.json').read_text())['rows']}
    xs = {x['name']: x for x in F114.inputs() if x['name'] in names}
    assert set(xs) == set(names) == set(f111) and len(names) == 33
    OUT.mkdir(parents=True, exist_ok=True)
    SOURCES.write_text(json.dumps({n: dict(sha256=xs[n]['sha256'], raw=[list(c) for c in xs[n]['raw']])
                                   for n in names}))
    by_cost = sorted(names, key=lambda n: f111[n]['check_cpu'])
    others = [n for n in by_cost if n != 'f2_g7_29']
    first = [others[0], others[len(others) // 2], others[-1], 'f2_g7_29']
    first = list(dict.fromkeys(first))
    return first + [n for n in by_cost if n not in first], f111


def main():
    order, f111 = prepare()
    rows = []
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for name in order:
            for arm in ('split', 'rup'):
                t = time.time()
                p = subprocess.run([sys.executable, '-m', 'experiments.claude_v2_charged_proofs', '--attempt', arm,
                                    name], capture_output=True, text=True, timeout=120)
                lines = [l for l in p.stdout.splitlines() if l.startswith('{')]
                r = json.loads(lines[-1]) if lines else dict(outcome=f'crashed:rc={p.returncode}',
                                                             stderr=p.stderr[-400:])
                r.update(name=name, arm=arm, wall=round(time.time() - t, 2),
                         f111_check_cpu=f111[name]['check_cpu'])
                rows.append(r)
                log.write(json.dumps(r) + '\n')
                log.flush()
                print(json.dumps({k: r.get(k) for k in ('name', 'arm', 'outcome', 'cpu_total', 'proof_bytes',
                                                        'peak_rss_bytes', 'cpu_by_stage')}), flush=True)
    from collections import Counter
    summary = {}
    for arm in ('split', 'rup'):
        rs = [r for r in rows if r['arm'] == arm]
        summary[arm] = dict(sources=len(rs), outcomes=dict(Counter(r['outcome'] for r in rs)),
                            certified=sorted(r['name'] for r in rs if r['outcome'] == 'certified'),
                            max_peak_rss_mb=round(max(r.get('peak_rss_bytes', 0) for r in rs) / 2**20, 1),
                            max_proof_bytes=max((r.get('proof_bytes', 0) for r in rs), default=0))
    summary['either_certified'] = sorted({r['name'] for r in rows if r['outcome'] == 'certified'})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, order=order, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        i = sys.argv.index('--attempt')
        attempt(sys.argv[i + 1], sys.argv[i + 2])
    elif '--check' in sys.argv:
        i = sys.argv.index('--check')
        print(check_saved(sys.argv[i + 1], sys.argv[i + 2]))
    else:
        main()
