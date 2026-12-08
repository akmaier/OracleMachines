"""V12: emit the compact certificate from assembled kernels, under V2's cold 10 s deadline.

V2's split arm emits with F85.make, which rebuilds every representative
kernel by a discover + replay (C17.strong_kernel). Here the kernels are
ASSEMBLED from one probe pass (F90.prepare / F90.assemble; identical to the
replayed kernels under locality, F81 / F90 / F97), and F85.make runs with
C17.strong_kernel bound to the assembler. Everything else -- the route, the
compact form (no `covers`), the file written, and F111's compact checker,
which still rebuilds every kernel by replay -- is unchanged from V2.

Phases:
  1. deadline: per source a fresh process with RLIMIT_CPU = 10 s from process
     start (V2's harness), stages import / load / route / emit / write / check;
  2. identity (no deadline): for every source, F85.make by replay and by
     assembly must give byte-identical compact certificates.

Run from the repository root: python3 -m experiments.claude_v12_assembled_emission
Written by Opus (Claude Opus 5.5) for todo.md task V12.
"""
import time
T0 = time.process_time()
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path

import experiments.claude_v2_charged_proofs as V2

OUT = Path('experiments/results/claude-v12-assembled-emission')


def assembled_make(cnf):
    from itertools import product
    import experiments.claude_f17_split_certificates as C17
    import experiments.claude_f67_pruned_certificates as F67
    import experiments.claude_f85_class_certificates as F85
    import experiments.claude_f90_incremental_kernels as F90
    groups, sts, covs, group_of, tables = F67.structure(cnf)
    prep = F90.prepare(cnf)
    index = {frozenset(p for gi, ci in enumerate(c) for p in covs[gi][ci]): c
             for c in product(*[range(len(x)) for x in covs])}
    saved = C17.strong_kernel
    C17.strong_kernel = lambda _cnf, ports: sorted(tuple(c) for c in F90.assemble(prep, index[frozenset(ports)]))
    try:
        return F85.make(cnf)
    finally:
        C17.strong_kernel = saved


def attempt(name):
    V2.STATE.update(stage='import', cpu={}, mark=T0)
    resource.setrlimit(resource.RLIMIT_CPU, (V2.LIMIT, V2.LIMIT + 2))
    signal.signal(signal.SIGXCPU, V2.on_xcpu)
    from collections import Counter
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f114_union as F114
    V2.stage('load')
    raw, cnf = V2.load(name)
    path = OUT / 'proofs' / f'{name}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    V2.stage('route')
    answer, _ = F114.route(raw, Counter())
    if answer is not False:
        V2.finish(dict(outcome='declined' if answer is None else 'wrong_sat'))
    V2.stage('emit')
    with F42.both_sides():
        cert = assembled_make(cnf)
    if cert is None:
        V2.finish(dict(outcome='no_certificate'))
    data = {k: v for k, v in cert.items() if k != 'covers'}
    V2.stage('write')
    path.write_text(json.dumps(data))
    size = path.stat().st_size
    V2.stage('check')
    import experiments.claude_f111_compact_certificates as F111
    with F42.both_sides():
        ok, why = F111.compact_check(cnf, json.loads(path.read_text()))
    V2.finish(dict(outcome='certified' if ok else f'rejected:{why}', proof_bytes=size))


def identity(name):
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f85_class_certificates as F85
    raw, cnf = V2.load(name)
    with F42.both_sides():
        t0 = time.process_time()
        a = F85.make(cnf)
        t1 = time.process_time()
        b = assembled_make(cnf)
        t2 = time.process_time()
    strip = lambda c: json.dumps({k: v for k, v in c.items() if k != 'covers'}, sort_keys=True)
    print(json.dumps(dict(identical=strip(a) == strip(b), replay_make=round(t1 - t0, 3),
                          assembled_make=round(t2 - t1, 3))), flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not V2.SOURCES.exists():
        V2.prepare()
    v2 = json.loads((V2.OUT / 'run.json').read_text())
    order = v2['order']
    old = {r['name']: r for r in v2['rows'] if r['arm'] == 'split'}
    rows = []
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for name in order:
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_v12_assembled_emission', '--attempt', name],
                               capture_output=True, text=True, timeout=120)
            lines = [l for l in p.stdout.splitlines() if l.startswith('{')]
            r = json.loads(lines[-1]) if lines else dict(outcome=f'crashed:rc={p.returncode}', stderr=p.stderr[-400:])
            r.update(name=name, v2_outcome=old[name]['outcome'])
            q = subprocess.run([sys.executable, '-m', 'experiments.claude_v12_assembled_emission', '--identity', name],
                               capture_output=True, text=True, timeout=3600)
            idl = [l for l in q.stdout.splitlines() if l.startswith('{')]
            r['identity'] = json.loads(idl[-1]) if idl else dict(error=q.stderr[-300:])
            rows.append(r)
            log.write(json.dumps(r) + '\n')
            log.flush()
            print(json.dumps({k: r.get(k) for k in ('name', 'outcome', 'v2_outcome', 'cpu_total', 'cpu_by_stage',
                                                    'identity')}), flush=True)
    from collections import Counter
    summary = dict(sources=len(rows), outcomes=dict(Counter(r['outcome'] for r in rows)),
                   v2_outcomes=dict(Counter(r['v2_outcome'] for r in rows)),
                   certified=sorted(r['name'] for r in rows if r['outcome'] == 'certified'),
                   identical=sum(r['identity'].get('identical') is True for r in rows),
                   replay_make_total=round(sum(r['identity'].get('replay_make', 0) for r in rows), 1),
                   assembled_make_total=round(sum(r['identity'].get('assembled_make', 0) for r in rows), 1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        attempt(sys.argv[sys.argv.index('--attempt') + 1])
    elif '--identity' in sys.argv:
        identity(sys.argv[sys.argv.index('--identity') + 1])
    else:
        main()
