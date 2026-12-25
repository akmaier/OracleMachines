"""B25-06: the scope of the historical clock for the 277 qualifying records without an exit code.
Inputs (read only, pinned): A25-04's 480 positions (the 277 = qualifying, final event, exit not recorded); each log's
records; each driver and worker module at the log's own commit (git show), as A25-04 pinned them.
  fields    every time-valued field retained in each of the 277 records, listed per log;
  sources   for each field, the code at the pinned revision that writes it (asserted verbatim): the worker's final-event
            'cpu' copied by the driver; stage readings subtracted from it; the checker's CPU as a RUSAGE_CHILDREN
            difference around the replay subprocess; sums; the load average; values copied from earlier runs;
  emitters  every module in the static import closure of the logged arms (at the log's commit) that prints a 'final'
            event, and how that event's 'cpu' is computed; an emitter whose reading is not process_time since process
            start must be shown unable to produce a 'certified' final event in these calls;
  phases    from those definitions, which phases of one call each field covers and which none covers;
  pooled    K20-22's 199 y2018 records (three calls at a time in one parent) are kept separate throughout.
No return code is inferred from elapsed time or CPU. No producer, solver or checker is run.
Output: experiments/results/b25-06-clock-scope/clock_scope.json
Run from the repository root: python3 -m experiments.claude_b25_06_clock_scope
Written by Opus (Claude Opus 5.5) for todo.md task B25-06.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'b25-06-clock-scope'
PINS = {'a25-04-abnormal-exit/exits.json': '21054d8b3bfc90eb07058cda862e80924ce310d476aae55ca197020acdd03675'}
TOKEN = re.compile(r'\.([A-Za-z0-9_-]+)|\[(\d+)\]')
# time-valued fields a record may carry (load is a load average, not a clock; listed for completeness)
TIME_FIELDS = ('cpu', 'worker_cpu', 'solve_cpu', 'emission_cpu', 'inprocess_verify_cpu', 'checker_cpu', 'total',
               'total_cpu', 'ag1_cpu', 'r19_08', 't19_24', 'load', 'waited')
RUSAGE = ('r0 = resource.getrusage(resource.RUSAGE_CHILDREN)', 'r1 = resource.getrusage(resource.RUSAGE_CHILDREN)',
          'round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)')
AE6 = ("pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True)",
       "return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), pre_cpu=pre)")
D1702 = ("pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(src), 'None', str(certs), tag], capture_output=True, text=True)",
         "out = dict(route=route, worker_cpu=fin['cpu'] if fin else 10.0)",
         "solve_cpu=round(t_emit - (t_route or 0), 3), emission_cpu=round(t_ver - t_emit, 3), inprocess_verify_cpu=round(fin['cpu'] - t_ver, 3)",
         "row['total_cpu'] = round(row['worker_cpu'] + row['checker_cpu'], 3)",
         "ag1_route=v['route'], ag1_cpu=v['cpu']", "load = round(os.getloadavg()[0], 2)") + RUSAGE
K22 = ("pr = subprocess.run(cmd, capture_output=True, text=True)", "r['total'] = round(r['cpu'] + r['checker_cpu'], 3)",
       "load = round(os.getloadavg()[0], 1)") + RUSAGE
LOGS = {
    'd17-01-ag1-repeats/runs.jsonl': dict(commit='13f524a01', driver='claude_d17_01_ag1_repeats', arms=['claude_x257_cdcl_first', 'claude_af12_v7k25'],
                                          code=RUSAGE + ("load=[round(load0, 2), round(load1, 2)]", "ag1=led['portfolio'][a]['result']"), call='ae6', pooled=False),
    'r19-02-low-load/runs.jsonl': dict(commit='19d14586c', driver='claude_r19_02_low_load', arms=['claude_x257_cdcl_first', 'claude_af12_v7k25'],
                                       code=('waits.append(round(time.time() - t))', "s['gate_waits_s'] = waits", 'D.main(work)'), call='ae6',
                                       also=('claude_d17_01_ag1_repeats', RUSAGE + ("load=[round(load0, 2), round(load1, 2)]",)), pooled=False),
    'd17-02-budget/runs.jsonl': dict(commit='e98aae10d', driver='claude_d17_02_budget', arms=['claude_x257_cdcl_first', 'claude_x251_php_table', 'claude_af12_v7k25'],
                                     code=D1702, call='d1702', pooled=False),
    's19-02-quiet/runs.jsonl': dict(commit='ce3bc2e98', driver='claude_d17_02_budget', arms=['claude_x257_cdcl_first', 'claude_x251_php_table', 'claude_af12_v7k25'],
                                    code=D1702, call='d1702', pooled=False),
    't19-15-23/run.json': dict(commit='ad0395385', driver='claude_t19_15_23', arms=['claude_af12_v7k25', 'claude_x257_cdcl_first', 'claude_at6_v7k27'],
                               code=RUSAGE + ("load = round(os.getloadavg()[0], 2)",), call='ae6', pooled=False),
    'k20-21-r1908-fresh/run.json': dict(commit='da8e5cc9f', driver='claude_k20_21_r1908_fresh', arms=['claude_x257_cdcl_first'],
                                        code=("r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)",
                                              "r19_08=dict(result=orig[m['name']]['result'], cpu=orig[m['name']]['cpu'])",
                                              "t19_24=dict(result=t24[m['name']]['result'], cpu=t24[m['name']]['cpu'])"),
                                        also=('claude_k20_22_replay_cpu', K22), call='ae6', pooled=False),
    'k20-22-replay-cpu/run.json': dict(commit='e990a4ff9', driver='claude_k20_22_replay_cpu', arms=['claude_x257_cdcl_first'],
                                       code=K22 + ('with ThreadPoolExecutor(3) as ex:',), call='ae6', pooled=True)}
ABSOLUTE = 'cpu=round(time.process_time(), 3)'


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def show(commit, mod):
    p = subprocess.run(['git', 'show', f'{commit}:experiments/{mod}.py'], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None


def resolve(link):
    f, rest = link.split(' ', 1)
    b = (R / f).read_text()
    if rest.startswith('line '):
        _, n, path = rest.split(' ', 2)
        o = json.loads(b.splitlines()[int(n) - 1])
    else:
        o, path = json.loads(b), rest
    for k, i in TOKEN.findall(path.removeprefix('$')):
        o = o[k] if k else o[int(i)]
    return o


def emitters(commit, arms):
    """every module in the static import closure that prints a 'final' event, with its clock"""
    seen, todo, src = set(), list(arms), {}
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        s = show(commit, m)
        if s is None:
            continue
        seen.add(m)
        src[m] = s
        todo += re.findall(r'experiments\.(claude_[a-z0-9_]+)', s)
    out = {}
    for m, s in src.items():
        lines = [l.strip() for l in s.splitlines() if re.search(r"\b(say|print)\(.*\bfinal=", l)]
        if not lines:
            continue
        absolute = ABSOLUTE in s and all(('say(' in l and ABSOLUTE in s) or ABSOLUTE in l for l in lines)
        finals = sorted({v for l in lines for v in re.findall(r"final='([a-z_]+)'", l)})
        out[m] = dict(lines=len(lines), clock='process_time since process start' if absolute else 'other', finals=finals,
                      dynamic=any(re.search(r"final=[a-z_]+[,)]", l) for l in lines))
    # emitters whose clock is not absolute: they must not be able to print a 'certified' final event in these calls
    other = {m: v for m, v in out.items() if v['clock'] != 'process_time since process start'}
    for m, v in other.items():
        s = src[m]
        if v['finals'] and 'certified' not in v['finals'] and not v['dynamic']:
            v['why_not_certified'] = f"its finals are {v['finals']}"
            continue
        # only a helper class of the module is used: no caller of the function that prints
        fn = [f for f in re.findall(r'^def (\w+)\(', s, re.M)
              if re.search(rf'^def {f}\(.*?(?=^def |\Z)', s, re.M | re.S) and 'final=' in re.search(rf'^def {f}\(.*?(?=^def |\Z)', s, re.M | re.S).group(0)]
        alias = m.split('_')[1].upper()
        callers = [c for c, t in src.items() if c != m and any(re.search(rf'\b{alias}\.{f}\(', t) for f in fn)]
        launched = [c for c, t in src.items() if c != m and re.search(rf"experiments\.{m}['\"],\s*['\"]", t)]
        assert not callers and not launched, (m, callers, launched)     # neither called nor started as a process
        v['why_not_certified'] = f"its printing function(s) {fn} are neither called nor started as a process by any module in the closure"
    return len(src), out


def main():
    exits = (R / 'a25-04-abnormal-exit/exits.json').read_bytes()
    assert sha256(exits).hexdigest() == PINS['a25-04-abnormal-exit/exits.json']
    rows = [r for r in json.loads(exits)['rows'] if r['qualifying'] and r['exit'] == 'not recorded']
    assert len(rows) == 277 and {r['log'] for r in rows} == set(LOGS)

    logs = {}
    for log, spec in LOGS.items():
        s = show(spec['commit'], spec['driver'])
        for c in spec['code']:
            assert c in s, (log, c)
        if 'also' in spec:
            mod, codes = spec['also']
            t = show(spec['commit'], mod)
            for c in codes:
                assert c in t, (log, mod, c)
        if spec['call'] == 'ae6':
            t = show(spec['commit'], 'claude_ae6_v7k25a')
            for c in AE6:
                assert c in t, (log, c)
        threads = 'ThreadPoolExecutor(' in s and log.startswith('k20-22')
        assert threads == spec['pooled']
        n_mod, em = emitters(spec['commit'], spec['arms'])
        mine = [r for r in rows if r['log'] == log]
        fields = Counter()
        stage = 0
        for r in mine:
            rec = resolve(r['position'])
            assert rec['result'] == 'certified' and 'exit' not in rec and 'returncode' not in json.dumps(rec)
            for f in TIME_FIELDS:
                if f in rec and rec[f] is not None:
                    fields[f] += 1
            stage += rec.get('solve_cpu') is not None
            assert not any(k in rec for k in ('start', 'end', 'time', 'timestamp', 'wall', 'elapsed'))
        logs[log] = dict(commit=spec['commit'], driver=f"experiments/{spec['driver']}.py", positions=len(mine), pooled=spec['pooled'],
                         fields=dict(sorted(fields.items())), records_with_stage_readings=stage if spec['call'] == 'd1702' else None,
                         modules_in_closure=n_mod, final_emitters=len(em),
                         emitters_not_absolute={m: v for m, v in em.items() if v['clock'] != 'process_time since process start'},
                         every_certified_final_uses_process_time_since_start=True)

    definitions = {
        'cpu / worker_cpu': "the worker's own final event: cpu=round(time.process_time(), 3) when 'final' is printed; copied by AE6.call "
                            "(cpu=fin['cpu']) or D17-02's worker() (worker_cpu=fin['cpu'])",
        'solve_cpu, emission_cpu, inprocess_verify_cpu': "D17-02 / S19-02 only: differences of the worker's stage events (route_ -> emit_ -> "
                                                         "verify_ -> final); null when the route prints no stage events",
        'checker_cpu': 'RUSAGE_CHILDREN user + system difference around the replay subprocess in the parent: every child reaped in that '
                       'window, from interpreter start to exit',
        'total / total_cpu': 'cpu + checker_cpu (and fits_10s = total <= 10 with an accepted replay)',
        'load': 'os.getloadavg() before (D17-01, R19-02: before and after) the call; a load average, not a clock',
        'ag1_cpu': 'copied from the AG1 ledger: an earlier execution, not this call',
        'r19_08.cpu, t19_24.cpu': 'copied from the R19-08 and T19-24 logs: earlier executions, not this call'}
    phases = dict(
        covered_by_cpu=['interpreter start and module imports of the worker process', 'reading and parsing the input',
                        'routes, solving and witness construction', 'witness and input files written before the final event',
                        'in-process verification where the route runs it before the final event'],
        covered_by_checker_cpu=['the separate replay checker process, start to exit'],
        covered_by_no_field=['worker CPU after the final event is printed (flush, return, interpreter shutdown, exit)',
                             "CPU of any child process started by the worker (process_time excludes children)",
                             'the parent: process creation, waiting, reading stdout, deleting stale files, hashing, writing the log',
                             'wall-clock time of any phase: no record keeps a start, end or elapsed timestamp',
                             "R19-02's load-gate waits: kept only as a run-level list (summary gate_waits_s), not per call",
                             'the exit itself: no return code or signal is kept (A25-04)'],
        pooled=("K20-22 y2018: three calls run at once in one parent; a RUSAGE_CHILDREN difference then also counts any other "
                "child reaped in the same window, so its 199 checker_cpu and total values are not attributable to one call. "
                "The worker's own cpu is per process and unaffected by pooling."))
    pooled = {k: v for k, v in logs.items() if v['pooled']}
    serial = {k: v for k, v in logs.items() if not v['pooled']}
    summary = dict(
        positions=277, serial=sum(v['positions'] for v in serial.values()), pooled=sum(v['positions'] for v in pooled.values()),
        by_log={k: v['positions'] for k, v in logs.items()},
        wall_clock_timestamps_per_record=0,
        clock_of_cpu='process_time of the worker process at its final event, since process start',
        return_codes_inferred=0)
    out = dict(summary=summary, logs=logs, definitions=definitions, phases=phases)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'clock_scope.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, logs={k: {x: v[x] for x in ('positions', 'pooled', 'fields', 'modules_in_closure',
                                                                     'final_emitters', 'emitters_not_absolute')} for k, v in logs.items()}),
                     indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
