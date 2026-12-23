"""O23-05: where each timing field of the 283 timing records comes from.
Inputs (read only): N23-09's 283 records, resolved to their own rows in the eight logs with M23-07's resolve; each
producer's code at the log's result commit (git show), with code snippets asserted; N23-09's record() classifier
(imported unchanged) for the controls.
  fields     per log, each timing field of the qualifying rows classed as
               measured  (by whom: the worker's own clock in its final event, or the parent's RUSAGE_CHILDREN difference
                         around the checker subprocess; the boundary of each reading),
               computed  (by the producer from measured fields: totals, fits flags, phase differences of stage stamps),
               absent    (the row has no such field; N23-09 / the evening review computed it downstream);
             and the computed fields recomputed from the row (total = round(worker + checker, 3); fits = total <= 10 and
             replay ok);
  checker    per log, the replay call in the producer: a subprocess (which module, which verifier), serial or inside a
             thread pool (D21-04: a process-wide RUSAGE_CHILDREN difference then also charges sibling children);
  controls   per log, a copy of one qualifying row (a) with checker_cpu removed, (b) with the replay label removed;
             each classed by the label-only rule (replay label 'model:ok' / 'cert:ok' => separate checker), by N23-09's
             record() and by the producer code.
No producer, checker or solver is run.
Output: experiments/results/o23-05-timing-fields/fields.json
Run from the repository root: python3 -m experiments.claude_o23_05_timing_fields
Written by Opus (Claude Opus 5.5) for todo.md task O23-05.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import subprocess

from experiments.claude_m23_07_call_identity import resolve
from experiments import claude_n23_09_timing_records as N9

R = Path('experiments/results')
OUT = Path('experiments/results/o23-05-timing-fields')
AE6_CALL = ("experiments/claude_ae6_v7k25a.py", ["pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one'",
                                                  "cpu=fin['cpu']", "to = pr.returncode in (-24, -9, 152, 137)"])
X207 = ("experiments/claude_x207_replay_v8.py", ["pr = subprocess.run([sys.executable, verifier, str(c)]",
                                                 "import verify_model as VM; ok, why = VM.verify(sys.argv[1])",
                                                 "return 'model:' + ('ok' if pr.returncode == 0"])
K22_REPLAY = ("experiments/claude_k20_22_replay_cpu.py", ["r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                                                          "pr = subprocess.run(cmd, capture_output=True, text=True)",
                                                          "r1 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                                                          "return f\"{kind}:{'ok' if pr.returncode == 0 else 'FAIL'}\", cpu"])
K22_CALL = ("experiments/claude_k20_22_replay_cpu.py", ["r = AE6.call(mod, src, certs, tag)",
                                                        "r['replay'], r['checker_cpu'], r['checker_out'] = replay(certs, tag)",
                                                        "r['total'] = round(r['cpu'] + r['checker_cpu'], 3)",
                                                        "r['fits_10s'] = r['total'] <= 10.0 and r['replay'].endswith('ok')"])
D1702 = ("experiments/claude_d17_02_budget.py", ["worker_cpu=fin['cpu'] if fin else 10.0",
                                                 "solve_cpu=round(t_emit - (t_route or 0), 3), emission_cpu=round(t_ver - t_emit, 3), inprocess_verify_cpu=round(fin['cpu'] - t_ver, 3)",
                                                 "r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                                                 "out = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')",
                                                 "row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)",
                                                 "row['fits_10s'] = row['total_cpu'] <= 10.0 and row['replay'].endswith('ok')"])
D1701 = ("experiments/claude_d17_01_ag1_repeats.py", ["r = AE6.call(ARMS[a], src, certs, nm)",
                                                      "r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                                                      "out = R.replay(certs, name, verifier='verifier/verify_certificate_v11.py')",
                                                      "r['replay'], r['checker_cpu'] = timed_replay(certs, nm)"])
LOGS = {
    'k20-22-replay-cpu/run.json': dict(
        commit='e990a4ff9', worker='cpu', total='total', concurrency='ThreadPoolExecutor(3) (y2018 stage)',
        code=[K22_CALL, K22_REPLAY, AE6_CALL,
              ("experiments/claude_k20_22_replay_cpu.py", ["with ThreadPoolExecutor(3) as ex:"])]),
    'k20-21-r1908-fresh/run.json': dict(
        commit='da8e5cc9f', worker='cpu', total='total', concurrency='serial',
        code=[("experiments/claude_k20_21_r1908_fresh.py", ["r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)",
                                                            "h = hashlib.sha256(wit.read_bytes()).hexdigest()",
                                                            "r['witness_sha256'] = h"]),
              K22_CALL, K22_REPLAY, AE6_CALL]),
    's19-02-quiet/runs.jsonl': dict(
        commit='ce3bc2e98', worker='worker_cpu', total='total_cpu', concurrency='serial',
        code=[("experiments/claude_t19_24_quiet_reruns.py", ["import experiments.claude_d17_02_budget as D",
                                                             "D.OUT = Path('experiments/results/s19-02-quiet')"]),
              D1702, X207]),
    'd17-02-budget/runs.jsonl': dict(commit='e98aae10d', worker='worker_cpu', total='total_cpu', concurrency='serial',
                                     code=[D1702, X207]),
    'k20-20-exit-records/runs.jsonl': dict(
        commit='04466ac3d', worker='worker_cpu', total='total_cpu', concurrency='serial',
        code=[("experiments/claude_k20_20_exit_records.py", ["out = dict(route=route, worker_cpu=fin['cpu'] if fin else 10.0)",
                                                             "v, cpu, _ = K22.replay(certs, tag)",
                                                             "row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)",
                                                             "row['fits_10s'] = row['total_cpu'] <= 10.0 and row['replay'].endswith('ok')"]),
              K22_REPLAY]),
    't19-15-23/run.json': dict(
        commit='ad0395385', worker='cpu', total=None, concurrency='serial',
        code=[("experiments/claude_t19_15_23.py", ["r = AE6.call(MOD[arm], src, certs, tag)",
                                                   "r0 = resource.getrusage(resource.RUSAGE_CHILDREN)",
                                                   "r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')",
                                                   "r['checker_cpu'] = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)"]),
              AE6_CALL, X207]),
    'd17-01-ag1-repeats/runs.jsonl': dict(commit='13f524a01', worker='cpu', total=None, concurrency='serial',
                                          code=[D1701, AE6_CALL, X207]),
    'r19-02-low-load/runs.jsonl': dict(
        commit='19d14586c', worker='cpu', total=None, concurrency='serial',
        code=[("experiments/claude_r19_02_low_load.py", ["import experiments.claude_d17_01_ag1_repeats as D",
                                                         "D.OUT = Path('experiments/results/r19-02-low-load')", "AE6.call = gated"]),
              D1701, AE6_CALL, X207]),
}
PHASES = ('solve_cpu', 'emission_cpu', 'inprocess_verify_cpu')
WORKER_CLOCK = ("experiments/claude_af12_v7k25.py", ["resource.setrlimit(resource.RLIMIT_CPU, (10, 11))",
                                                     "say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)"])


def show(commit, path):
    return subprocess.run(['git', 'show', f'{commit}:{path}'], capture_output=True, text=True, check=True).stdout


def assert_code(commit, items):
    out = []
    for path, snippets in items:
        text = show(commit, path)
        missing = [s for s in snippets if s not in text]
        assert not missing, (commit, path, missing)
        out.append(dict(module=path, snippets=snippets))
    return out


def label_only(row):
    return 'separate checker' if row.get('replay') in ('model:ok', 'cert:ok') else 'no checker'


def n23_09(row, worker):
    r = N9.record('G', 'x', row, worker, None, 'copy', None)
    return dict(checker=r['checker'], fit=r['fit'], implied=r['implied'])


def main():
    recs = json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']
    by_log = defaultdict(list)
    for e in recs:
        name, pos = e['at'].split(' ', 1)
        by_log[name].append((e, resolve(str(R / name), pos)))
    assert set(by_log) == set(LOGS) and sum(map(len, by_log.values())) == 283
    logs = {}
    for name, spec in LOGS.items():
        code = assert_code(spec['commit'], spec['code'])
        rows = by_log[name]
        w, t = spec['worker'], spec['total']
        fields, checks = Counter(), Counter()
        for e, raw in rows:
            for k, cls in ((w, 'measured: the worker process clock (process_time) in its final event, 10.0 when killed'),
                           ('checker_cpu', 'measured: parent RUSAGE_CHILDREN difference around the checker subprocess'),
                           ('witness_sha256', 'measured: sha256 of the witness file, taken by the producer after the call')):
                if k in raw and raw[k] is not None:
                    fields[f'{k} | {cls}'] += 1
            if t:
                if t in raw:
                    fields[f'{t} | computed by the producer: round(worker + checker, 3)'] += 1
                    checks['total = round(worker + checker, 3)' if Decimal(str(raw[t])) == round(Decimal(str(raw[w])) + Decimal(str(raw['checker_cpu'])), 3)
                           else 'total differs from worker + checker'] += 1
            else:
                fields['total | absent in the row (computed downstream by N23-09 / the evening review)'] += 1
            if 'fits_10s' in raw:
                fields['fits_10s | computed by the producer: total <= 10 and replay ok'] += 1
                checks['fits_10s matches' if raw['fits_10s'] == (raw[t] <= 10 and raw['replay'].endswith('ok')) else 'fits_10s differs'] += 1
            else:
                fields['fits_10s | absent in the row (computed downstream)'] += 1
            for p in PHASES:
                if p in raw:
                    fields[f"{p} | {'computed by the producer from the worker’s stage CPU stamps' if raw[p] is not None else 'null (gate route: no stage events)'}"] += 1
                else:
                    fields[f'{p} | absent'] += 1
            checks[f"replay label {raw.get('replay')}"] += 1
        e0, raw0 = rows[0]
        a = deepcopy(raw0)
        a.pop('checker_cpu')
        b = deepcopy(raw0)
        b.pop('replay')
        controls = [dict(copy='checker_cpu removed', label_only=label_only(a), n23_09=n23_09(a, w),
                         code='a separate checker process ran (producer code); its CPU reading is absent, so no total'),
                    dict(copy='replay label removed', label_only=label_only(b), n23_09=n23_09(b, w),
                         code='a separate checker process ran (producer code); its CPU reading is present, its outcome is absent')]
        base = dict(label_only=label_only(raw0), n23_09=n23_09(raw0, w))
        logs[name] = dict(rows=len(rows), originals=len({e['source'] for e, _ in rows}), result_commit=spec['commit'],
                          worker_field=w, total_field=t, checker_concurrency=spec['concurrency'],
                          checker_reading_exposed_to_siblings=spec['concurrency'] != 'serial',
                          code=code, fields=dict(sorted(fields.items())), checks=dict(sorted(checks.items())),
                          control_base=dict(at=e0['at'], **base), controls=controls)
    worker_clock = assert_code('ad0395385', [WORKER_CLOCK])
    summary = dict(
        logs={n: dict(rows=v['rows'], concurrency=v['checker_concurrency'], total=v['total_field'] or 'absent',
                      fits='producer' if any(k.startswith('fits_10s | computed') for k in v['fields']) else 'absent',
                      phases=sorted({k.split(' | ')[1] for k in v['fields'] if k.split(' | ')[0] in PHASES}))
              for n, v in logs.items()},
        totals=dict(Counter(k for v in logs.values() for k, n in v['fields'].items() for _ in range(n))),
        checks=dict(Counter(k for v in logs.values() for k, n in v['checks'].items() for _ in range(n))),
        controls=dict(Counter(f"{c['copy']}: label-only {c['label_only']} / N23-09 {c['n23_09']['checker']} (fit {c['n23_09']['fit']})"
                              for v in logs.values() for c in v['controls'])),
        exposed_rows=sum(v['rows'] for v in logs.values() if v['checker_reading_exposed_to_siblings']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'fields.json').write_text(json.dumps(dict(summary=summary, worker_clock=worker_clock, logs=logs),
                                                indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
