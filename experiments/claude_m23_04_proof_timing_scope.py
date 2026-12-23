"""M23-04: the scope of the twelve historical proof timings, from the saved code and logs only (nothing is rerun).
Records: cnf-opus-dec16-noon/proof-audit.jsonl (discovery_cpu, check_cpu per AC1 proof; written by the review's
random_proofs.py) and ac1-random-misses/run.jsonl (AC1's own cdcl arm, claude_ac1_random_misses.py).
Phase trace: each producer function is parsed with ast; every time.process_time() read is located, and every statement
is placed by source position relative to those reads: before the first read, inside a measured interval, between
intervals, or after the last read. Calls are named per statement, so the phases (source generation and hashing,
DIMACS parsing, discovery, RUP checking, proof serialization, proof hashing, compression, file writing, process start
and imports) are read off the code rather than assumed. The timer is time.process_time(): CPU of the calling process
only (pool workers: each child's own CPU).
The worker-plus-checker definition is read from D17-02's docstring and code: worker CPU = the worker process's final
CPU event (its whole process: route, solve, emission, in-process verification), checker CPU = getrusage(RUSAGE_CHILDREN)
user + system around a separate verifier process on the written artifact; fit = worker + checker <= 10 s.
Per proof: both producers' readings (never mixed), the Decimal sum and whether it is <= 10, the margin to 10, and the
phases with no measurement. No missing CPU is inferred.
Output: experiments/results/m23-04-proof-timing-scope/scope.json.
Run from the repository root: python3 -m experiments.claude_m23_04_proof_timing_scope
Written by Opus (Claude Opus 5.5) for todo.md task M23-04.
"""
import ast
from decimal import Decimal
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'm23-04-proof-timing-scope'
LIMIT = Decimal('10')
PRODUCERS = [
    dict(name='Dec 16 noon replay', file='experiments/results/cnf-opus-dec16-noon/random_proofs.py', func='replay',
         log='cnf-opus-dec16-noon/proof-audit.jsonl', fields=('discovery_cpu', 'check_cpu')),
    dict(name='AC1 (original run)', file='experiments/claude_ac1_random_misses.py', func='arm',
         log='ac1-random-misses/run.jsonl', fields=('discovery_cpu', 'check_cpu')),
]
DEF = dict(file='experiments/claude_d17_02_budget.py', func_worker='stages', func_checker='replay')


def is_timer(node):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'process_time'
            and isinstance(node.func.value, ast.Name) and node.func.value.id == 'time')


def calls_in(node):
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and not is_timer(n):
            f = n.func
            out.append(ast.unparse(f))
    return sorted(set(out))


def trace(path, func):
    src = Path(path).read_text()
    tree = ast.parse(src)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func)
    stmts = []

    def walk(body, depth=0):
        for s in body:
            if isinstance(s, (ast.If, ast.Try, ast.For, ast.While, ast.With)):
                stmts.append((s, depth, True))
                for attr in ('body', 'orelse', 'finalbody'):
                    walk(getattr(s, attr, []) or [], depth + 1)
                for h in getattr(s, 'handlers', []) or []:
                    walk(h.body, depth + 1)
            else:
                stmts.append((s, depth, False))
    walk(fn.body)
    timers = sorted({n.lineno for s, _, hdr in stmts if not hdr for n in ast.walk(s) if is_timer(n)})
    rows = []
    for s, depth, hdr in stmts:
        own_timer = [n.lineno for n in ast.walk(s) if is_timer(n)] if not hdr else []
        line = s.lineno
        before = [t for t in timers if t < line]
        text = ast.unparse(s).splitlines()[0][:140] if not hdr else ast.unparse(s).splitlines()[0][:140]
        body = sorted({n.lineno for b in getattr(s, 'body', []) for n in ast.walk(b) if hasattr(n, 'lineno')}) if hdr and isinstance(s, ast.If) else []
        rows.append(dict(line=line, depth=depth, header=hdr, text=text, timer_read=bool(own_timer), if_body_lines=body,
                         after_timer_reads=len(before), calls=[] if hdr else calls_in(s)))
    return dict(file=path, function=func, timer_lines=timers, statements=rows)


def phases_replay(t):
    """Dec 16 replay: reads at start, solved, end (one straight-line function)"""
    lines = t['timer_lines']
    assert len(lines) == 3, lines
    start, solved, end = lines
    seg = lambda lo, hi: [s['text'] for s in t['statements'] if lo < s['line'] < hi and not s['timer_read']]
    return [
        dict(phase='source regeneration (rng, clauses, dimacs) and source hash', measured=False, statements=seg(0, start)),
        dict(phase='discovery: cdcl(clauses, Counter()) on in-memory clauses', measured='discovery_cpu', statements=seg(start, solved)),
        dict(phase='RUP check: check_rup(normalize(clauses), lines) on the in-memory proof (normalize included)', measured='check_cpu', statements=seg(solved, end)),
        dict(phase='proof serialization, proof hash, gzip compression, .rup.gz and .cnf writes, result row', measured=False, statements=seg(end, 10 ** 6)),
        dict(phase='process start, imports, pool dispatch; later check_saved.py re-check of the written bytes', measured=False,
             statements=['(outside replay(); ProcessPoolExecutor(4) children; check_saved.py records no CPU)']),
    ]


def phases_ac1(t):
    """AC1: t0 read once, then per branch t1 and the stop reads; the cdcl branch is the one in the log rows"""
    st = t['statements']
    t0 = next(s['line'] for s in st if s['timer_read'] and s['text'].startswith('t0 ='))
    cd = next(s['line'] for s in st if 'run_slice' in s['text'])
    t1 = [s['line'] for s in st if s['timer_read'] and s['text'].startswith('t1 =') and s['line'] > cd][0]
    stop_d = next(s['line'] for s in st if s['timer_read'] and 'discovery_cpu' in s['text'] and s['line'] > cd)
    stop_c = [s['line'] for s in st if s['timer_read'] and 'check_cpu' in s['text'] and 'UNSAT' in s['text']][0]
    skip = {l for s in st if s['text'].startswith(("if kind == 'model'", "if r[0] == 'SAT'")) for l in s['if_body_lines']}
    seg = lambda lo, hi: [s['text'] for s in st if lo < s['line'] < hi and not s['timer_read'] and s['line'] not in skip]
    imports = [s['text'] for s in st if s['line'] < t0 and s['text'].startswith(('import', 'sys.path'))]
    return [
        dict(phase='file read, source hash, DIMACS parse (read_dimacs), row setup', measured=False, statements=[x for x in seg(0, t0) if x not in imports]),
        dict(phase='discovery: V93.run_slice(V89.cdcl) with its 600 s slice wrapper (the model branch is not taken for this arm)', measured='discovery_cpu',
             statements=seg(t0, stop_d)),
        dict(phase='RUP check: check_rup(normalize(cnf), proof) on the in-memory proof', measured='check_cpu', statements=seg(t1, stop_c + 1)),
        dict(phase='proof serialization and writing', measured=False, statements=['(none: the cdcl UNSAT branch writes no proof file)']),
        dict(phase='process start, imports (inside arm(), before t0), Pool(3) dispatch', measured=False, statements=imports),
    ]


def main():
    traces = {p['name']: trace(p['file'], p['func']) for p in PRODUCERS}
    phases = {PRODUCERS[0]['name']: phases_replay(traces[PRODUCERS[0]['name']]), PRODUCERS[1]['name']: phases_ac1(traces[PRODUCERS[1]['name']])}
    dsrc = Path(DEF['file']).read_text()
    definition = dict(file=DEF['file'], docstring=ast.get_docstring(ast.parse(dsrc)).split('\n')[0:9],
                      worker=trace(DEF['file'], DEF['func_worker'])['statements'], checker=trace(DEF['file'], DEF['func_checker'])['statements'])
    dec16 = {r['id']: r for r in map(json.loads, (R / PRODUCERS[0]['log']).read_text().splitlines())}
    ac1 = {r['id']: r for r in map(json.loads, (R / PRODUCERS[1]['log']).read_text().splitlines()) if r['arm'] == 'cdcl'}
    assert dec16.keys() == ac1.keys() and len(dec16) == 12
    rows = []
    for sid in sorted(dec16):
        a, b = dec16[sid], ac1[sid]
        sa = Decimal(str(a['discovery_cpu'])) + Decimal(str(a['check_cpu']))
        sb = Decimal(str(b['discovery_cpu'])) + Decimal(str(b['check_cpu']))
        rows.append(dict(id=sid, input=a['sha256'], proof_lines=dict(dec16=a['lines'], ac1=b['proof_lines']), same_length=a['lines'] == b['proof_lines'],
                         dec16=dict(discovery_cpu=a['discovery_cpu'], check_cpu=a['check_cpu'], sum=str(sa), at_most_10=sa <= LIMIT, margin_to_10=str(LIMIT - sa)),
                         ac1=dict(discovery_cpu=b['discovery_cpu'], check_cpu=b['check_cpu'], sum=str(sb), at_most_10=sb <= LIMIT),
                         ratio_ac1_to_dec16=str((sb / sa).quantize(Decimal('0.01')))))
    four = [r for r in rows if r['dec16']['at_most_10']]
    summ = dict(
        proofs=len(rows), same_proof_length_in_both=sum(r['same_length'] for r in rows),
        dec16_sums_at_most_10=[dict(id=r['id'], sum=r['dec16']['sum'], margin=r['dec16']['margin_to_10'], ac1_sum=r['ac1']['sum']) for r in four],
        ac1_sums_at_most_10=sum(r['ac1']['at_most_10'] for r in rows),
        ratio_range=[min(r['ratio_ac1_to_dec16'] for r in rows), max(r['ratio_ac1_to_dec16'] for r in rows)],
        measured_vs_unmeasured={k: [dict(phase=p['phase'], measured=p['measured']) for p in v] for k, v in phases.items()},
        reconciliation=[
            'worker CPU (D17-02) is the whole worker process: start, parse, route, solve, emission (serialization and writing) and in-process verification',
            "the Dec 16 sums cover only the solve call and an in-process RUP check on the in-memory proof: no process start, parse, serialization or write",
            'checker CPU (D17-02) is a separate verifier process on the written artifact; no such process was timed for these proofs (check_saved.py records none)',
            "the Dec 16 check_cpu is therefore an in-process verification, not the independent checker term",
            'the two producers time the same proof lengths on different runs and disagree by the ratio range above; they are kept apart'])
    assert len(four) == 4 and summ['ac1_sums_at_most_10'] == 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summ, phases=phases, definition=definition, rows=rows, traces=traces), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for k, v in phases.items():
        print('==', k)
        for p in v:
            print(' ', p['measured'], '|', p['phase'])
            for s in p['statements']:
                print('      ', s)


if __name__ == '__main__':
    main()
