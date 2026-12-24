"""R24-04: the two time boundaries of K20-21 (worker clock; worker + checker total), from the code at the producer
revision and the existing records only.
Inputs (read only): at da8e5cc9f the producer experiments/claude_k20_21_r1908_fresh.py, its call / replay helper
(claude_k20_22_replay_cpu), AE6.call (claude_ae6_v7k25a), the worker chain from claude_x257_cdcl_first.worker to
claude_x1_one_clock.worker (followed statically through '<module>.worker(' calls), and the K20-21 log (asserted equal to
HEAD); E21-01's k20-21.tar.gz for the deposited witness bytes.
  locate     each step of one call, by file and line at the revision: load reading, input check, deletion of old
             files, worker start, the worker's own input hash and parse, routes, witness emission, the worker's
             in-process check, the final event that carries the clock, parent-side event parsing, independent checker,
             witness hashing and the archive copy;
  boundary   for each step: inside the worker clock (process_time of the worker process, read at the final event),
             inside the checker CPU (RUSAGE_CHILDREN delta around the checker process), or untimed (no record);
  records    which of these the log actually keeps, per row; SAT (model) and UNSAT (certificate + proof) calls compared;
  writer     which writer produced the deposited witness bytes, from their key order.
No missing time is estimated. No solver, producer or checker is run.
Output: experiments/results/r24-04-k2021-boundaries/boundaries.json
Run from the repository root: python3 -m experiments.claude_r24_04_k2021_boundaries
Written by Opus (Claude Opus 5.5) for todo.md task R24-04.
"""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('experiments/results')
OUT = Path('experiments/results/r24-04-k2021-boundaries')
REV = 'da8e5cc9f'
LOG = 'k20-21-r1908-fresh/run.json'
P = 'experiments/claude_k20_21_r1908_fresh.py'
K22 = 'experiments/claude_k20_22_replay_cpu.py'
AE6 = 'experiments/claude_ae6_v7k25a.py'
X1 = 'experiments/claude_x1_one_clock.py'
X248 = 'experiments/claude_x248_gate_slice.py'
X201 = 'experiments/claude_x201_v7k12.py'
# (step, file, snippet, where the cost falls)
STEPS = [
    ('load reading', K22, 'load = round(os.getloadavg()[0], 1)', 'untimed (a reading, not a cost record)'),
    ('input check (sha256 of the source against the manifest)', P,
     "assert hashlib.sha256(src.read_bytes()).hexdigest() == m['sha256'], m['name']", 'untimed'),
    ('deletion of old <tag>.* files', AE6, "for q in Path(d).glob(f'{name}.*'):", 'untimed'),
    ('worker process start', AE6, "pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name], capture_output=True, text=True)",
     'worker clock (process_time counts from process start: interpreter start-up and imports included)'),
    ('first read of the input in the worker (line count for the gate)', X248,
     "X214.GATE = gate_slice(Path(cnf_path).read_bytes().count(b'\\n'))", 'worker clock (before the first setrlimit; still process CPU)'),
    ('CPU limit', X1, 'resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))', 'limit on the same process CPU'),
    ('worker input read and hash', X1, 'h = hashlib.sha256(raw_bytes).hexdigest()', 'worker clock'),
    ('worker parse', X1, 'cnf = [tuple(c) for c in VM.read_dimacs(raw_bytes)]', 'worker clock'),
    ('routes', X1, "res = decide(route, cnf, work) if sl is None else V93.run_slice(lambda: decide(route, cnf, work), sl)", 'worker clock'),
    ('model emission (SAT)', X1, "p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))", 'worker clock'),
    ('proof emission (UNSAT)', X1, "(out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\\n' for c in lines))", 'worker clock'),
    ('certificate emission (UNSAT)', X1, "p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, **cert)))", 'worker clock'),
    ('in-process model check (SAT)', X1, 'ok, why = VM.verify(p)', 'worker clock'),
    ('in-process certificate check (UNSAT)', X1, 'ok, why = VC.verify(p)', 'worker clock'),
    ('final event: the clock is read here', X1, 'say(final=r, route=route, answer=ans, sha256=h)', 'end of the worker clock'),
    ('clock definition', X1, 'print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)', 'process_time of the worker'),
    ('worker exit after the final event', X1, 'say(final=r, route=route, answer=ans, sha256=h)\n            return',
     'untimed (after the clock is read)'),
    ('parent parses the events; keeps only the final one', AE6, "fin = next((e for e in ev if 'final' in e), None)", 'untimed'),
    ('stage events dropped', AE6, "return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'), pre_cpu=pre)",
     'untimed; per-stage clocks not kept'),
    ('independent checker: certificate', K22, "cmd, kind = [sys.executable, verifier, str(c)], 'cert'", 'checker CPU'),
    ('independent checker: model', K22, "import verify_model as VM; ok, why = VM.verify(sys.argv[1])", 'checker CPU'),
    ('checker CPU reading', K22, 'cpu = round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)', 'RUSAGE_CHILDREN delta around the checker'),
    ('total', K22, "r['total'] = round(r['cpu'] + r['checker_cpu'], 3)", 'worker clock + checker CPU'),
    ('witness lookup', P, "wit = next((work / f'{tag}.{k}' for k in ('cert.json', 'model.json') if (work / f'{tag}.{k}').exists()), None)", 'untimed'),
    ('witness hashing', P, 'h = hashlib.sha256(wit.read_bytes()).hexdigest()', 'untimed'),
    ('archive copy (first copy per digest)', P, 'shutil.copyfile(wit, objs / h)', 'untimed'),
]


def git(*a, text=True):
    return subprocess.run(['git', *a], capture_output=True, text=text, check=True).stdout


def chain():
    """'<module>.worker*(' calls from x257's worker down to the module whose worker prints the final event."""
    out, mod, fn = [], 'experiments.claude_x257_cdcl_first', 'worker'
    while True:
        s = git('show', f"{REV}:{mod.replace('.', '/')}.py")
        t = ast.parse(s)
        f = next(n for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and n.name == fn)
        alias = {a.asname or a.name: a.name for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names
                 if a.name.startswith('experiments.')}
        out.append(dict(module=mod, function=fn, line=f.lineno,
                        sets_cpu_limit='setrlimit' in ast.get_source_segment(s, f)))
        nxt = [(alias[n.func.value.id], n.func.attr) for n in ast.walk(f) if isinstance(n, ast.Call)
               and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
               and n.func.value.id in alias and 'worker' in n.func.attr]
        if not nxt:
            return out
        mod, fn = nxt[0]


def where(path, snippet):
    s = git('show', f'{REV}:{path}')
    assert s.count(snippet) >= 1, (path, snippet)
    return s[:s.index(snippet)].count('\n') + 1


def main():
    assert git('show', f'{REV}:{R}/{LOG}', text=False) == (R / LOG).read_bytes()
    assert 'ThreadPoolExecutor' not in git('show', f'{REV}:{P}')   # one call at a time: no sibling in the checker delta
    steps = [dict(step=st, file=f, line=where(f, s), code=s, boundary=b) for st, f, s, b in STEPS]
    ch = chain()
    assert ch[0]['module'].endswith('x257_cdcl_first') and ch[-1]['module'].endswith('x1_one_clock')
    first_limit = next(i for i, c in enumerate(ch) if c['sets_cpu_limit'])
    # the route recorded by every row is X1's plan entry 'cdcl'
    x1 = git('show', f'{REV}:{X1}')
    assert "'cdcl': [('cdcl', None)]" in x1
    log = json.loads((R / LOG).read_bytes())['rows']
    assert len(log) == 12
    keys = Counter(tuple(sorted(r)) for r in log)
    assert len(keys) == 1
    kept = sorted(next(iter(keys)))
    # writer: key order of the deposited witnesses
    with tarfile.open(R / 'e21-01-timer-deposit/k20-21.tar.gz') as t:
        tar = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
    orders = Counter()
    for r in log:
        b = tar[r['witness_sha256']]
        assert sha256(b).hexdigest() == r['witness_sha256']
        orders[tuple(json.loads(b))] += 1
    x201 = git('show', f'{REV}:{X201}')
    assert "dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)" in x201
    writer = {
        'deposited key orders': {', '.join(k): n for k, n in sorted(orders.items())},
        'X1 writes': 'format, cnf_sha256, kind, proof (certificate); format, cnf_sha256, true (model)',
        'X201 writes': 'format, kind, proof, cnf_sha256 (certificate)',
        'reading': 'the six certificates have X1\'s key order, not X201\'s: X1.worker (route cdcl) wrote them'}
    assert orders == {('format', 'cnf_sha256', 'kind', 'proof'): 6, ('format', 'cnf_sha256', 'true'): 6}
    # per truth: what is timed and recorded
    def span(xs, k):
        v = sorted(x[k] for x in xs)
        return dict(min=v[0], max=v[-1], n=len(v))
    cmp = {}
    for truth, label in ((True, 'SAT (model)'), (False, 'UNSAT (certificate + proof)')):
        xs = [r for r in log if r['truth'] is truth]
        assert all(r['result'] == 'certified' and r['route'] == 'cdcl' for r in xs)
        cmp[label] = dict(
            calls=len(xs), inputs=len({r['name'] for r in xs}), replay=dict(Counter(r['replay'] for r in xs)),
            worker_cpu=span(xs, 'cpu'), checker_cpu=span(xs, 'checker_cpu'), total=span(xs, 'total'),
            load=span(xs, 'load'),
            total_equals_sum=all(abs(r['total'] - round(r['cpu'] + r['checker_cpu'], 3)) < 1e-9 for r in xs),
            fits_10s=sum(r['fits_10s'] for r in xs),
            inside_worker_clock=['interpreter start-up and imports', 'input read, hash and parse', 'routes',
                                 'model write' if truth else 'proof and certificate write',
                                 'in-process ' + ('verify_model' if truth else 'verify_certificate') + ' check'],
            inside_checker_cpu=['checker start-up', 'verify_model (python -c, no -I) on <tag>.model.json' if truth
                                else 'verify_certificate_v11 on <tag>.cert.json, reading the .rup it names'],
            untimed=['load reading', 'input check in the parent', 'deletion of old files', 'process spawn and wait',
                     'worker exit after the final event', 'event parsing', 'witness lookup',
                     'witness hashing (' + ('model.json' if truth else 'cert.json only; the .rup is never hashed') + ')',
                     'archive copy (first copy per digest)'],
            distinct_witnesses=len({r['witness_sha256'] for r in xs}))
    records = dict(
        kept_per_row=kept,
        timed_and_recorded=['cpu (worker clock at the final event)', 'checker_cpu', 'total = cpu + checker_cpu'],
        not_recorded=['per-stage worker clocks (import, route, emit, verify events are printed by the worker and '
                      'dropped by AE6.call)', 'CPU of the parent process', 'worker CPU after the final event',
                      'any time for the input check, witness hashing or archive copy'],
        context_only=['load (1-minute load average before the call)'])
    summary = dict(
        revision=REV, rows=len(log), chain_depth=len(ch), first_cpu_limit_at=ch[first_limit],
        final_event_by=f'{X1} worker (plan route cdcl)', comparison=cmp, records=records, writer=writer,
        boundaries=dict(
            worker_clock='process_time of the worker process from its start to the final event, including start-up, '
                         'imports, the gate\'s first read before any setrlimit, the input hash, solving, witness writes '
                         'and the in-process check',
            total='worker clock + RUSAGE_CHILDREN CPU of the separate checker process (serial loop: no sibling '
                  'children inside the delta)',
            unknown='everything the parent does outside the two processes, and the worker after its final event; '
                    'no record holds these costs, so none is estimated'))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'boundaries.json').write_text(json.dumps(dict(summary=summary, steps=steps, chain=ch), indent=1,
                                                    sort_keys=True) + '\n')
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
