"""P24-04: which clock assumptions can be checked.
Inputs (read only): the producers' code at the result commits of the logs behind N23-09's records (git show only;
nothing is executed); N23-09's records resolved to their rows; K20-21's log and the two files it copied values from, at
its result commit and at HEAD.
  chains     per arm and result commit, the worker delegation chain from the arm's entry point: every call of a
             `worker*` function of an imported experiments module inside a worker body, followed breadth first;
             each module's event emitters (`say` / print of an event with cpu) and their rounding; RLIMIT_CPU settings;
             and the places where the code that runs differs from the file (attribute patches on imported modules,
             install() calls, exec / compile, conditional wrappers);
  stages     for the routes of the selected v7k23t rows, the modules in the chain that emit the route, emit and verify
             stage events;
  parent     the parent's reading of the final event (AE6.call / D17-02's worker), its defaults (10.0 on a kill, None
             on an error, 0 for a missing route stamp) and its rounding;
  K20-21     per stored field: the code that produced it, the rounding or default, and, for the copied R19-08 / T19-24
             values, exact equality with the source file at the result commit and at HEAD;
  records    per selected record: the arm, the clock path, and whether a default or a missing measurement is involved.
Where history cannot pin the runtime code (patches applied at run time, inputs that choose a branch), the uncertainty is
recorded, not resolved.
Output: experiments/results/p24-04-clock-trace/clock_trace.json
Run from the repository root: python3 -m experiments.claude_p24_04_clock_trace
Written by Opus (Claude Opus 5.5) for todo.md task P24-04.
"""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess

from experiments.claude_m23_07_call_identity import resolve
from experiments.claude_o23_02_bundle_provenance import call_of

R = Path('experiments/results')
OUT = Path('experiments/results/p24-04-clock-trace')
# log: (result commit, arm map module, arm map)
ARMS = {
    'k20-22-replay-cpu/run.json': ('e990a4ff9', {None: 'claude_x257_cdcl_first'}),
    'k20-21-r1908-fresh/run.json': ('da8e5cc9f', {None: 'claude_x257_cdcl_first'}),
    't19-15-23/run.json': ('ad0395385', {'v7k25': 'claude_af12_v7k25', 'v7k23': 'claude_x257_cdcl_first', 'v7k27': 'claude_at6_v7k27'}),
    's19-02-quiet/runs.jsonl': ('ce3bc2e98', {'v7k23': 'claude_x257_cdcl_first', 'v7k23t': 'claude_x251_php_table', 'v7k25': 'claude_af12_v7k25'}),
    'd17-02-budget/runs.jsonl': ('e98aae10d', {'v7k23': 'claude_x257_cdcl_first', 'v7k23t': 'claude_x251_php_table', 'v7k25': 'claude_af12_v7k25'}),
    'k20-20-exit-records/runs.jsonl': ('04466ac3d', {'v7k23': 'claude_x257_cdcl_first', 'v7k23t': 'claude_x251_php_table', 'v7k25': 'claude_af12_v7k25'}),
    'd17-01-ag1-repeats/runs.jsonl': ('13f524a01', {'v7k23': 'claude_x257_cdcl_first', 'v7k25': 'claude_af12_v7k25'}),
    'r19-02-low-load/runs.jsonl': ('19d14586c', {'v7k23': 'claude_x257_cdcl_first', 'v7k25': 'claude_af12_v7k25'}),
}
ARM_MAP_CODE = [
    ('e98aae10d', 'experiments/claude_d17_02_budget.py',
     "ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}"),
    ('ad0395385', 'experiments/claude_t19_15_23.py',
     "MOD = {'v7k27': 'experiments.claude_at6_v7k27', 'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k25': 'experiments.claude_af12_v7k25'}"),
    ('13f524a01', 'experiments/claude_d17_01_ag1_repeats.py',
     "ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k25': 'experiments.claude_af12_v7k25'}"),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', "r = call('experiments.claude_x257_cdcl_first', S / 'w6' / 'src' / f'{i}.cnf', certs, i)"),
    ('da8e5cc9f', 'experiments/claude_k20_21_r1908_fresh.py', "r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)"),
    ('ce3bc2e98', 'experiments/claude_x251_php_table.py', "X257.worker(cnf_path, truth, outdir, name)"),
]
PARENT = [
    ('ce3bc2e98', 'experiments/claude_ae6_v7k25a.py', [
        "fin = next((e for e in ev if 'final' in e), None)",
        "return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), pre_cpu=pre)",
        "to = pr.returncode in (-24, -9, 152, 137)",
        "return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None, pre_cpu=pre,"]),
    ('e98aae10d', 'experiments/claude_d17_02_budget.py', [
        "out = dict(route=route, worker_cpu=fin['cpu'] if fin else 10.0)",
        "solve_cpu=round(t_emit - (t_route or 0), 3)",
        "note='route without stage events (gate route): only worker CPU'"]),
    ('e990a4ff9', 'experiments/claude_k20_22_replay_cpu.py', [
        "cpu = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)",
        "r['total'] = round(r['cpu'] + r['checker_cpu'], 3)",
        "load = round(os.getloadavg()[0], 1)"]),
]
K21_FIELDS = {
    'cpu': "AE6.call: the final event's cpu (round(time.process_time(), 3) in the worker); 10.0 on a kill, None on an error",
    'checker_cpu': 'K20-22 replay(): round(RUSAGE_CHILDREN difference, 3) around the checker subprocess (serial here)',
    'total': "K20-22 call(): round(cpu + checker_cpu, 3)",
    'fits_10s': "K20-22 call(): total <= 10.0 and replay.endswith('ok')",
    'load': 'K20-22 call(): round(os.getloadavg()[0], 1) before the call',
    'witness_sha256': 'K20-21: sha256 of the witness file read after the call',
    'r19_08.cpu': 'copied from experiments/results/r19-08-skyscrapers9/eval.jsonl (an earlier run, December 19)',
    't19_24.cpu': 'copied from experiments/results/t19-24-quiet/r19-08/eval.jsonl (an earlier run, December 20)',
}
EMIT = re.compile(r'cpu=round\(time\.process_time\(\)(?: - (\w+))?, (\d)\)')
EVENT_PRINT = re.compile(r'print\(json\.dumps\(dict\((?:kw|stage)')
PATCH = re.compile(r'^\s+(\w+)\.(\w+(?:\[\w+\])?) = (.+)$', re.M)


def show(commit, path):
    r = subprocess.run(['git', 'show', f'{commit}:{path}'], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def bodies(text, prefix='worker'):
    return {m.group(1): m.group(0) for m in re.finditer(rf'^def ({prefix}\w*)\(.*?(?=^\S|\Z)', text, re.M | re.S)}


def chain(commit, start):
    """breadth-first over worker* calls of imported experiments modules inside worker bodies"""
    seen, order, todo = set(), [], [(start, 'worker')]
    edges = []
    while todo:
        mod, fn = todo.pop(0)
        if (mod, fn) in seen:
            continue
        seen.add((mod, fn))
        text = show(commit, f'experiments/{mod}.py')
        if text is None:
            order.append(dict(module=mod, function=fn, missing=True))
            continue
        b = bodies(text).get(fn)
        if b is None:
            order.append(dict(module=mod, function=fn, missing=True))
            continue
        alias = {a: m for m, a in re.findall(r'import experiments\.(\w+) as (\w+)', text)}
        nxt = [(alias[a], f) for a, f in re.findall(r'(\w+)\.(worker\w*)\b', b) if a in alias]
        for x in nxt:
            edges.append((f'{mod}.{fn}', f'{x[0]}.{x[1]}'))
            todo.append(x)
        order.append(dict(module=mod, function=fn, missing=False, calls=[f'{m}.{f}' for m, f in dict.fromkeys(nxt)]))
    return order, edges


def clocks(commit, mod):
    text = show(commit, f'experiments/{mod}.py') or ''
    lines = text.splitlines()
    emit = Counter()
    other = []
    for i, l in enumerate(lines, 1):
        for start, digits in EMIT.findall(l):
            emit[f"{'difference from ' + start if start else 'absolute'}, {digits} decimals"] += 1
        if 'process_time' in l and not EMIT.search(l) and re.search(r"\bcpu\b\s*[=:]|'cpu'", l):
            other.append(dict(line=i, code=l.strip()[:160]))
    say_defs = [l.strip()[:160] for l in lines if re.match(r'\s*(say = lambda|def say\()', l)]
    stage_events = sorted(set(re.findall(r"say\(stage=f?'([a-z_]+)", text)))
    rlimit = sorted(set(re.findall(r'RLIMIT_CPU, \(([^)]+)\)', text)))
    patches = []
    for b in bodies(text).values():
        for m in PATCH.finditer(b):
            if m.group(1)[0].isupper() and m.group(1) not in ('Path',):
                patches.append(f'{m.group(1)}.{m.group(2)} = {m.group(3)[:80]}')
    dynamic = sorted({k for k in ('exec(', 'compile(', 'importlib', '__import__', 'install()', 'install(') if k in text})
    return dict(event_cpu=dict(emit), say_definitions=say_defs, stage_events=stage_events, rlimit_cpu=rlimit,
                other_cpu_readings=other, runtime_patches=patches, dynamic=dynamic)


def main():
    for commit, path, snippet in ARM_MAP_CODE:
        assert snippet in show(commit, path), (commit, path)
    parent = []
    for commit, path, snippets in PARENT:
        text = show(commit, path)
        for s in snippets:
            assert s in text, (commit, path, s)
        parent.append(dict(commit=commit, module=path, snippets=snippets))
    recs = json.loads((R / 'n23-09-timing-records/records.json').read_bytes())['records']
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    prefixes = {r['name']: r['sha256'] for r in json.loads((R / 'r19-08-skyscrapers9/manifest.json').read_bytes())}
    # chains per (commit, arm module) actually used by the selection
    used = defaultdict(list)
    records = []
    for e in recs:
        name, pos = e['at'].split(' ', 1)
        run, call, src, raw = call_of(e, w6, prefixes)
        commit, arms = ARMS[name]
        arm = raw.get('arm')
        mod = arms[arm if arm in arms else None]
        used[(commit, mod)].append(e['at'])
        records.append(dict(at=e['at'], run=run, call=call, arm=arm or 'v7k23 (fixed)', commit=commit, entry=mod,
                            route=raw.get('route'), result=raw.get('result'), fit=e['fit'], phases=e['phase_status']))
    chains = {}
    for (commit, mod), ats in sorted(used.items()):
        order, edges = chain(commit, mod)
        mods = list(dict.fromkeys(x['module'] for x in order))
        per = {m: clocks(commit, m) for m in mods}
        rounding = Counter(k for m in mods for k, n in per[m]['event_cpu'].items() for _ in range(n))
        chains[f'{commit} {mod}'] = dict(
            records=len(ats), modules=len(mods), missing=[f"{x['module']}.{x['function']}" for x in order if x['missing']],
            order=[f"{x['module']}.{x['function']}" for x in order], edges=edges,
            event_cpu_rounding=dict(rounding),
            absolute_event_clock_not_3_decimals=sorted({m for m in mods for k in per[m]['event_cpu']
                                                        if k.startswith('absolute') and not k.endswith('3 decimals')}),
            modules_with_say=sum(bool(per[m]['say_definitions']) for m in mods),
            say_definitions=dict(Counter(s for m in mods for s in per[m]['say_definitions'])),
            stage_emitters={m: per[m]['stage_events'] for m in mods if per[m]['stage_events']},
            rlimit_cpu=dict(Counter(r for m in mods for r in per[m]['rlimit_cpu'])),
            other_cpu_readings={m: per[m]['other_cpu_readings'] for m in mods if per[m]['other_cpu_readings']},
            runtime_patches={m: per[m]['runtime_patches'] for m in mods if per[m]['runtime_patches']},
            dynamic={m: per[m]['dynamic'] for m in mods if per[m]['dynamic']})
    # the selected v7k23t rows: routes and their stage emitters
    v23t = [r for r in records if r['arm'] == 'v7k23t']
    route_emitters = {}
    for r in v23t:
        c = chains[f"{r['commit']} {r['entry']}"]
        if r['route']:
            route_emitters.setdefault(f"{r['commit']} {r['route']}", sorted(
                m for m, st in c['stage_emitters'].items()
                if any(s in st for s in ('route_', 'emit_', 'verify_')) or f"route_{r['route']}" in st))
    # K20-21: copied values against their sources, at the result commit and at HEAD
    k21c = 'da8e5cc9f'
    rows = json.loads(show(k21c, 'experiments/results/k20-21-r1908-fresh/run.json'))['rows']
    copies = []
    for key, path in (('r19_08', 'experiments/results/r19-08-skyscrapers9/eval.jsonl'),
                      ('t19_24', 'experiments/results/t19-24-quiet/r19-08/eval.jsonl')):
        at_c = {r['name']: r for r in map(json.loads, show(k21c, path).splitlines())}
        at_h = {r['name']: r for r in map(json.loads, Path(path).read_text().splitlines())}
        for r in rows:
            s, h = at_c[r['name']], at_h[r['name']]
            copies.append(dict(field=key, name=r['name'], run=r['run'], stored=r[key],
                               equal_at_result_commit=r[key] == dict(result=s['result'], cpu=s['cpu']),
                               equal_at_head=r[key] == dict(result=h['result'], cpu=h['cpu']),
                               source_keys=sorted(s)))
    k21 = dict(fields=K21_FIELDS, copies=dict(Counter(f"{c['field']}: equal at result commit {c['equal_at_result_commit']}, at HEAD {c['equal_at_head']}"
                                                      for c in copies)),
               copied_values=sorted({(c['field'], c['name'][:16], json.dumps(c['stored'], sort_keys=True)) for c in copies}),
               stored_decimals=dict(Counter(f"{k}: {len(str(r[k]).split('.')[1]) if '.' in str(r[k]) else 0}"
                                            for r in rows for k in ('cpu', 'checker_cpu', 'total'))),
               copied_into_selection=False)
    assert all(c['equal_at_result_commit'] for c in copies)
    # defaults and missing measurements in the selection
    for r in records:
        raw = resolve(str(R / r['at'].split(' ', 1)[0]), r['at'].split(' ', 1)[1])
        w = raw.get('worker_cpu', raw.get('cpu'))
        r['default_worker_10'] = w == 10.0 and r['result'] != 'certified'
        r['worker_decimals'] = len(str(w).split('.')[1]) if '.' in str(w) else 0
    summary = dict(
        records=len(records), by_arm=dict(Counter(f"{r['commit']} {r['arm']}" for r in records)),
        chains={k: dict(records=v['records'], modules=v['modules'], missing=v['missing'], rounding=v['event_cpu_rounding'],
                        absolute_not_3=v['absolute_event_clock_not_3_decimals'], rlimit=v['rlimit_cpu'],
                        patched_modules=len(v['runtime_patches']), dynamic=sorted(v['dynamic']))
                for k, v in chains.items()},
        v7k23t_records=len(v23t), v7k23t_routes=dict(Counter(f"{r['route']} ({r['phases']})" for r in v23t)),
        v7k23t_stage_emitters=route_emitters,
        defaults_in_selection=sum(r['default_worker_10'] for r in records),
        worker_decimals=dict(Counter(r['worker_decimals'] for r in records)),
        k20_21=dict(copies=k21['copies'], stored_decimals=k21['stored_decimals']))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'clock_trace.json').write_text(json.dumps(dict(summary=summary, parent=parent, chains=chains, k20_21=k21,
                                                          records=records), indent=1, sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
