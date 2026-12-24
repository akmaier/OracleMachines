"""P24-03: trace the serial subset to its source records.
Inputs (read only): N23-09's 283 records (83 serial, 200 K20-22), each resolved to its own log row; the eight logs and
their Git history (git log / git rev-parse; the producers' code at the result commit, snippets asserted); and, as the
only other places searched for measurements, the named deposits: the eight logs' other rows, M23-07's call-identity
index, X251's W6 run log (the originals' first timing), and the ten deposit indexes O23-04 enumerated.
  revisions  per log, the commits that touched it, the result commit, whether the blob at HEAD equals the blob at the
             result commit, and the producer modules at that commit (last change at or before it);
  scope      per log, how the calls ran (serial, or ThreadPoolExecutor(3)), and the scope of each CPU reading: the
             worker's own process clock, and the parent's RUSAGE_CHILDREN difference around the checker subprocess,
             which in a serial producer contains only that checker and in a pool every child reaped by the process in
             that window (siblings' workers and checkers included);
  records    per record, its log, result commit, serial or pool, and both readings' scopes;
  elsewhere  per original, every other archived measurement of the same input in the named deposits, by full input
             digest: the log, row, arm, result, readings and how that run executed; a measurement is never moved to
             another call: overlaps are listed, not merged;
  unmatched  rows in the eight logs whose input cannot be resolved to a digest; deposits that hold no timing at all.
No producer, checker or solver is run.
Output: experiments/results/p24-03-serial-trace/serial_trace.json
Run from the repository root: python3 -m experiments.claude_p24_03_serial_trace
Written by Opus (Claude Opus 5.5) for todo.md task P24-03.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess

from experiments.claude_o23_02_bundle_provenance import call_of
from experiments.claude_p24_02_fit_outcome import LOGS as P2LOGS, rows_of

R = Path('experiments/results')
OUT = Path('experiments/results/p24-03-serial-trace')
POOL = 'ThreadPoolExecutor(3)'
# log: (run label, producer modules, how calls ran, snippets asserted at the result commit)
PRODUCERS = {
    'k20-22-replay-cpu/run.json': ('K20-22', ['experiments/claude_k20_22_replay_cpu.py', 'experiments/claude_ae6_v7k25a.py'],
                                   POOL + ' over y2018 calls; r1901 serial',
                                   ["with ThreadPoolExecutor(3) as ex:", "rows = list(ex.map(one, ids))",
                                    "r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                                    "for rnd in range(3):"]),
    'k20-21-r1908-fresh/run.json': ('K20-21', ['experiments/claude_k20_21_r1908_fresh.py'], 'serial', []),
    't19-15-23/run.json': ('T19-23', ['experiments/claude_t19_15_23.py'], 'serial',
                           ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)"]),
    's19-02-quiet/runs.jsonl': ('S19-02', ['experiments/claude_t19_24_quiet_reruns.py', 'experiments/claude_d17_02_budget.py'],
                                'serial', ["import experiments.claude_d17_02_budget as D"]),
    'd17-02-budget/runs.jsonl': ('D17-02', ['experiments/claude_d17_02_budget.py'], 'serial',
                                 ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)"]),
    'k20-20-exit-records/runs.jsonl': ('K20-20', ['experiments/claude_k20_20_exit_records.py'], 'serial', []),
    'd17-01-ag1-repeats/runs.jsonl': ('D17-01', ['experiments/claude_d17_01_ag1_repeats.py'], 'serial',
                                      ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)"]),
    'r19-02-low-load/runs.jsonl': ('R19-02', ['experiments/claude_r19_02_low_load.py', 'experiments/claude_d17_01_ag1_repeats.py'],
                                   'serial', ["import experiments.claude_d17_01_ag1_repeats as D"]),
}
POOL_SNIPPETS = {  # concurrency constructs searched in each producer module at its result commit
    'pool': ['ThreadPoolExecutor', 'multiprocessing', 'Pool(']}
W6 = ('x251-php-table/w6/run.jsonl', 'e2102674d', 'experiments/claude_x238_w6.py',
      ["with ThreadPoolExecutor(3) as ex", "pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one'"])
DEPOSITS = ['i22-05-aggregate-index/index.json', 'd20-05-replay-index/index.json', 'd20-01-inventory/inventory.json',
            'd21-01-deposit/manifest.json', 'd21-05-y2018-deposit/index.json', 'e21-01-timer-deposit/index.json',
            'k22-04-dec14-index/index.json', 'k22-07-deposit-audit/audit.json', 'l22-10-deposit-reconcile/reconcile.json',
            'm23-03-historical-ledger/ledger.json']
TIME_KEYS = {'cpu', 'checker_cpu', 'worker_cpu', 'total', 'total_cpu'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def walk_timed(o, digests, ids):
    if isinstance(o, dict):
        if TIME_KEYS & set(o) and any(isinstance(v, str) and (v in digests or v in ids) for v in o.values()):
            yield o
        for v in o.values():
            yield from walk_timed(v, digests, ids)
    elif isinstance(o, list):
        for v in o:
            yield from walk_timed(v, digests, ids)


def main():
    recs = json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']
    w6rows = [json.loads(l) for l in (R / W6[0]).read_text().splitlines()]
    w6 = {r['id']: r['bytes_sha256'] for r in w6rows}
    prefixes = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())}
    verdict = {r['source']: r['verdict'] for r in json.loads((R / 'l22-04-selection-reconcile/selection.json').read_bytes())['rows']}
    # revisions and scope
    logs = {}
    for name, (run, mods, how, snippets) in PRODUCERS.items():
        path = f'experiments/results/{name}'
        commits = git('log', '--format=%h', '--reverse', '--', path).split()
        rc = P2LOGS[name][2]
        assert commits[0] == rc, (name, commits)
        same = git('rev-parse', f'{rc}:{path}') == git('rev-parse', f'HEAD:{path}')
        text = ''.join(git('show', f'{rc}:{m}') for m in mods)
        for s in snippets:
            assert s in text, (name, s)
        pool = any(p in text for p in POOL_SNIPPETS['pool'])
        assert pool == (run == 'K20-22'), name
        modinfo = [dict(module=m, last_change_at_or_before=git('log', '-1', '--format=%h %as', rc, '--', m).strip())
                   for m in mods]
        logs[name] = dict(run=run, commits=commits, result_commit=rc, blob_unchanged_since=same, producers=modinfo,
                          execution=how,
                          checker_scope=('RUSAGE_CHILDREN difference in a process running three calls at once: includes '
                                         'any sibling worker or checker reaped in the window' if run == 'K20-22' else
                                         'RUSAGE_CHILDREN difference around the one checker subprocess (serial)'),
                          worker_scope="the worker's own process clock (time.process_time in its final event)")
    # records
    out, by_src = [], defaultdict(list)
    for e in recs:
        name, pos = e['at'].split(' ', 1)
        run, call, src, raw = call_of(e, w6, prefixes)
        serial = run != 'K20-22'
        x = dict(at=e['at'], run=run, call=call, source=src, verdict=verdict[src], fit=e['fit'],
                 worker=e['worker'], checker_cpu=e['checker_cpu'], result_commit=logs[name]['result_commit'],
                 execution='serial' if serial else POOL, checker_scope=logs[name]['checker_scope'])
        out.append(x)
        by_src[src].append(x)
    serial = [x for x in out if x['execution'] == 'serial' and x['fit']]
    pool = [x for x in out if x['execution'] == POOL]
    assert len(serial) == 83 and len(pool) == 200
    s_orig = {x['source'] for x in serial}
    p_orig = {x['source'] for x in pool if x['fit']}
    assert len(s_orig) == 16 and len(p_orig) == 199 and not s_orig & p_orig
    # other measurements in the named deposits
    selected = {x['at'] for x in out}
    sources = set(by_src)
    other = defaultdict(list)
    unresolved = Counter()
    for name, (sections, worker, rc, _) in P2LOGS.items():
        d = json.loads((R / name).read_bytes()) if sections else None
        for pos, row in rows_of(name, sections):
            at = f'{name} {pos}'
            if at in selected:
                continue
            if 'id' in row:
                src = w6.get(row['id'])
            elif 'name' in row and row['name'] in prefixes:
                src = prefixes[row['name']]
            elif pos.startswith('$.r1901'):
                src = d['r1901']['source_sha256']
            else:
                src = None
            if src is None:
                unresolved[name.split('/')[0] + ' ' + pos.split('[')[0]] += 1
                continue
            if src in sources:
                other[src].append(dict(where=at, kind='other row of the eight logs', arm=row.get('arm'),
                                       result=row.get('result'), worker=row.get(worker), checker_cpu=row.get('checker_cpu'),
                                       execution='serial' if not name.startswith('k20-22') or pos.startswith('$.r1901') else POOL))
    m7 = json.loads((R / 'm23-07-call-identity/identity.json').read_bytes())['rows']
    m7_other = Counter()
    for x in m7:
        f = x['file'].split('experiments/results/')[1]
        if f in P2LOGS or x['identity'] not in ('original receipt', 'repeated execution'):
            m7_other[f"{x['producer']}: {x['identity']}{' (in the eight logs)' if f in P2LOGS else ''}"] += 1
            continue
        src = w6.get(x['w6_id'])
        if src in sources:
            other[src].append(dict(where=f"{f} {x['at']}", kind='execution indexed by M23-07 outside the eight logs',
                                   arm=x['exec_fields'].get('arm'), result=x['result'], worker=x['worker'],
                                   checker_cpu=x['checker'], execution='not pinned here (producer code not traced)'))
            m7_other[f"{x['producer']}: {x['identity']} (searched)"] += 1
        else:
            m7_other[f"{x['producer']}: {x['identity']} (other inputs)"] += 1
    w6text = git('show', f'{W6[1]}:{W6[2]}')
    for s in W6[3]:
        assert s in w6text
    for r in w6rows:
        if r['bytes_sha256'] in sources:
            for arm in sorted(k for k, v in r.items() if isinstance(v, dict)):
                other[r['bytes_sha256']].append(dict(where=f"{W6[0]} id {r['id']}", kind='X251 W6 first timing (worker only)',
                                                     arm=arm, result=r[arm]['result'], worker=r[arm].get('cpu'),
                                                     checker_cpu=None, execution=POOL + ' (X238 runner at ' + W6[1] + ')'))
    ids = {x['call'] for x in pool} | {x['call'].split('_')[0] for x in serial}
    deposit_timed = {f: sum(1 for _ in walk_timed(json.loads((R / f).read_bytes()), sources, ids)) for f in DEPOSITS}
    originals = []
    for src, xs in sorted(by_src.items()):
        o = other.get(src, [])
        ser = [y for y in o if y['execution'] == 'serial']
        originals.append(dict(
            source=src, verdict=xs[0]['verdict'], subset='serial' if src in s_orig else POOL if src in p_orig else 'over budget only',
            selected_calls=[f"{x['run']} {x['call']}" for x in xs],
            other_measurements=dict(Counter(f"{y['kind']} / {y['execution']} / {y['result']}"
                                            f"{' / checker reading' if y['checker_cpu'] is not None else ''}" for y in o)),
            other_serial_with_checker=sum(y['checker_cpu'] is not None for y in ser),
            other=o))

    def vs(sel):
        return dict(total=len(sel), SAT=sum(o['verdict'] == 'SAT' for o in sel), UNSAT=sum(o['verdict'] == 'UNSAT' for o in sel))
    pool_o = [o for o in originals if o['subset'] == POOL]
    serial_o = [o for o in originals if o['subset'] == 'serial']
    summary = dict(
        records=len(out), serial_fit_records=len(serial), pool_records=len(pool),
        serial_originals=vs(serial_o), pool_originals=vs(pool_o),
        logs={k: dict(run=v['run'], commits=v['commits'], blob_unchanged_since=v['blob_unchanged_since'],
                      execution=v['execution']) for k, v in logs.items()},
        records_by_scope=dict(Counter(f"{x['execution']}: {x['checker_scope'][:60]}" for x in out)),
        pool_originals_with_other_serial_measurement=vs([o for o in pool_o if any(y['execution'] == 'serial' for y in o['other'])]),
        pool_originals_with_other_serial_checker_reading=vs([o for o in pool_o if o['other_serial_with_checker']]),
        pool_originals_with_w6_worker_only=vs([o for o in pool_o if any(y['kind'].startswith('X251') for y in o['other'])]),
        serial_originals_with_other_serial_measurement=vs([o for o in serial_o if any(y['execution'] == 'serial' for y in o['other'])]),
        serial_originals_with_other_serial_checker_reading=vs([o for o in serial_o if o['other_serial_with_checker']]),
        other_measurements=dict(Counter(f"{y['kind']} / {y['execution']} / {y['result']}"
                                        f"{' / checker reading' if y['checker_cpu'] is not None else ''}"
                                        for o in originals for y in o['other'])),
        m23_07_rows=dict(sorted(m7_other.items())),
        deposits_with_timing_rows_for_these_inputs=deposit_timed,
        unresolved_rows_in_eight_logs=dict(unresolved),
        over_budget=[dict(source=o['source'], calls=o['selected_calls'], other=o['other_measurements'])
                     for o in originals if o['subset'] == 'over budget only'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'serial_trace.json').write_text(json.dumps(dict(summary=summary, logs=logs, originals=originals, records=out),
                                                      indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
