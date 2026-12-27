"""E27-05: the four copied comparisons of the selected K20-21 calls, traced through archived records.
The four selected calls (D27-05: comparator kind 'copied') are K20-21 run.json rows whose fields r19_08 and t19_24
hold a result and CPU time copied from earlier runs. For each of the 8 copied fields this module finds, from the
committed records and code only (git objects at fixed commits):
  run       which file the field was copied from: the K20-21 code frozen before its run (a66167408) names the file for
            each field; that file's commit history (committed once, before the freeze)
  position  the line of that file holding the same input name, and the row of the run's eval.json with the same
            (n, k, kind); the name's full digest from the run's manifest, which must equal U24-08's source digest
  arm       not recorded in any row (the rows carry the route 'cdcl' only). The calling code at each run's commit
            names the worker module; its blob, and the blobs of the call wrappers, are compared across the commits
  value     the copied result and CPU against the source row, for all three K20-21 runs of the member
  time-only the rows of both source files with the same result and CPU, regardless of name: a match by time alone
            is ambiguous when this is more than one
A field is 'identified' when run and position are each unique and its value equals the source row; its arm is
reported separately as 'by code only' or 'unresolved'. Ambiguous or unmatched fields stay unresolved.
Outputs: experiments/results/e27-05-copied/{fields.csv, summary.json}
Run from the repository root with Git history available:  python3 -B -m experiments.claude_e27_05_copied  (about 1 s)
Exit 0 when every expectation holds as recorded; 1 if a field is unresolved or a check fails; 2 if a git object or
an input file is missing.
Written by Opus (Claude Opus 5.5) for todo.md task E27-05.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
OUT = R / 'e27-05-copied'
CALLS = 'd27-05-calls/calls.csv'
K21 = ('da8e5cc9fed0d7f7073bed072a8b6f041ea6be11', 'experiments/results/k20-21-r1908-fresh/run.json')
K21_FROZEN = ('a66167408', 'experiments/claude_k20_21_r1908_fresh.py')
SOURCES = {  # copied field: (run, commit of the results, eval.jsonl, eval.json, manifest, code commit, code path)
    'r19_08': ('R19-08, December 19', 'f6eb96e98', 'experiments/results/r19-08-skyscrapers9/eval.jsonl',
               'experiments/results/r19-08-skyscrapers9/eval.json',
               'experiments/results/r19-08-skyscrapers9/manifest.json', 'dca91604d',
               'experiments/claude_r19_08_skyscrapers9.py'),
    't19_24': ('T19-24 rerun of R19-08, December 20', 'ce3bc2e98', 'experiments/results/t19-24-quiet/r19-08/eval.jsonl',
               'experiments/results/t19-24-quiet/r19-08/eval.json',
               'experiments/results/t19-24-quiet/r19-08/manifest.json', '2227eda13',
               'experiments/claude_t19_24_quiet_reruns.py'),
}
WORKER = 'experiments/claude_x257_cdcl_first.py'
WRAPPERS = ('experiments/claude_ae6_v7k25a.py', 'experiments/claude_aq4_skyscrapers.py',
            'experiments/claude_r19_08_skyscrapers9.py')
# the call path of each run: (commit, file, text that must appear in it)
CALLPATH = {
    'K20-21 (selected calls)': [(K21_FROZEN[0], K21_FROZEN[1], "K22.call('experiments.claude_x257_cdcl_first'"),
                                (K21_FROZEN[0], 'experiments/claude_k20_22_replay_cpu.py', 'r = AE6.call(mod, src')],
    'R19-08': [('dca91604d', 'experiments/claude_r19_08_skyscrapers9.py', 'AQ4.evaluate'),
               ('dca91604d', 'experiments/claude_aq4_skyscrapers.py',
                "AE6.call('experiments.claude_x257_cdcl_first'")],
    'T19-24': [('2227eda13', 'experiments/claude_t19_24_quiet_reruns.py', "R8.evaluate(str(scratch / 'r1908'))"),
               ('2227eda13', 'experiments/claude_aq4_skyscrapers.py',
                "AE6.call('experiments.claude_x257_cdcl_first'")],
}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True)


def show(commit, path):
    p = git('show', f'{commit}:{path}')
    if p.returncode:
        raise FileNotFoundError(f'{commit}:{path}')
    return p.stdout.decode()


def blob(commit, path):
    p = git('rev-parse', f'{commit}:{path}')
    return p.stdout.decode().strip() if p.returncode == 0 else ''


def commits_of(path):
    return git('log', '--format=%H %cI', '--', path).stdout.decode().split('\n')[:-1]


def main():
    try:
        calls = list(csv.DictReader(io.StringIO((R / CALLS).read_text())))
        u = {r['id']: r for r in csv.DictReader(io.StringIO((R / 'u24-08-archive-table/archive_table.csv').read_text()))}
        k21 = json.loads(show(*K21))['rows']
        frozen = show(*K21_FROZEN)
        src = {f: dict(jsonl=[json.loads(x) for x in show(c, jl).splitlines()], js=json.loads(show(c, j))['rows'],
                       manifest={m['name']: m for m in json.loads(show(c, mf))})
               for f, (_, c, jl, j, mf, *_x) in SOURCES.items()}
        code = {run: [(c, p, t in show(c, p)) for c, p, t in steps] for run, steps in CALLPATH.items()}
    except FileNotFoundError as e:
        print('missing input:', e)
        return 2
    copied = [c for c in calls if c['comparator_kind'] == 'copied']
    assert len(copied) == 4, len(copied)
    checks = {}
    # run: the frozen K20-21 code names the file for each field; each file was committed once, before the freeze
    freeze_time = git('log', '-1', '--format=%cI', K21_FROZEN[0]).stdout.decode().strip()
    for f, (run, c, jl, *_r) in SOURCES.items():
        hist = commits_of(jl)
        checks[f'{f}: the frozen K20-21 code reads {jl}'] = jl in frozen and f'{f}=dict(' in frozen
        checks[f'{f}: {jl} committed once, at {c}'] = len(hist) == 1 and hist[0].startswith(
            git('rev-parse', c).stdout.decode().strip())
        checks[f'{f}: committed before the K20-21 freeze'] = hist[0].split()[1] < freeze_time if hist else False
    # arm: the call path in each run's code, and the worker and wrapper blobs at every commit involved
    for run, steps in code.items():
        for c, p, ok in steps:
            checks[f'{run}: call path at {c} in {p}'] = ok
    commits = sorted({c for s in CALLPATH.values() for c, _, _ in s} | {SOURCES[f][1] for f in SOURCES} | {K21[0][:9]})
    worker_blobs = {c: blob(c, WORKER) for c in commits}
    wrapper_blobs = {w: {c: blob(c, w) for c in commits} for w in WRAPPERS}
    checks['worker module blob identical at every commit'] = len(set(worker_blobs.values())) == 1 and all(
        worker_blobs.values())
    for w, b in wrapper_blobs.items():
        checks[f'{w} blob identical at every commit'] = len(set(b.values())) == 1 and all(b.values())
    rows = []
    for cl in sorted(copied, key=lambda r: r['id']):
        oid = cl['id']
        member = [r for r in k21 if r['name'] == oid]
        sel_index = int(cl['selected'].split('[')[1].rstrip(']'))
        sel = k21[sel_index]
        for f, (run, c, jl, j, mf, *_r) in SOURCES.items():
            s = src[f]
            values = {json.dumps(r[f], sort_keys=True) for r in member}
            by_name = [i for i, r in enumerate(s['jsonl']) if r['name'] == oid]
            line = by_name[0] if len(by_name) == 1 else None
            row = s['jsonl'][line] if line is not None else {}
            js_idx = [i for i, r in enumerate(s['js']) if (r[0], r[1], r[2]) == (row.get('n'), row.get('k'),
                                                                                  row.get('kind'))]
            js_row = s['js'][js_idx[0]] if len(js_idx) == 1 else None
            man = s['manifest'].get(oid, {})
            time_only = [(other_f, i + 1, r['name']) for other_f in SOURCES for i, r in
                         enumerate(src[other_f]['jsonl']) if (r['result'], r['cpu']) == (sel[f]['result'],
                                                                                        sel[f]['cpu'])]
            value_ok = (line is not None and sel[f] == dict(result=row['result'], cpu=row['cpu'])
                        and len(values) == 1)
            js_ok = js_row is not None and (js_row[5], js_row[7]) == (row['result'], row['cpu'])
            digest_ok = man.get('sha256') == u[oid]['source']
            identified = value_ok and js_ok and digest_ok and line is not None
            rows.append(dict(
                id=oid, verdict=cl['verdict'], selected=cl['selected'], field=f, copied_result=sel[f]['result'],
                copied_cpu=sel[f]['cpu'], same_in_all_k20_21_runs=len(values) == 1 and len(member) == 3,
                run=run, source=f'{c}:{jl}', source_line=line + 1 if line is not None else '',
                eval_json_row=js_idx[0] if len(js_idx) == 1 else '', name_rows_in_source=len(by_name),
                full_digest_from_manifest_equals_u24_08=digest_ok, value_equals_source_row=value_ok,
                eval_json_agrees=js_ok, route=row.get('route'),
                arm_recorded_in_row='arm' in row, arm='by code only: x257_cdcl_first via AE6.call, blobs identical'
                if checks['worker module blob identical at every commit'] and all(
                    ok for steps in code.values() for _, _, ok in steps) else 'unresolved',
                time_only_candidates=len(time_only),
                time_only_rows='; '.join(f'{x}:{n} {nm}' for x, n, nm in time_only),
                in_the_480_positions=False,
                status='identified' if identified else 'unresolved'))
    OUT.mkdir(parents=True, exist_ok=True)
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    (OUT / 'fields.csv').write_text(b.getvalue())
    summary = dict(task='E27-05', copied_calls=[r['id'] for r in copied], fields=len(rows),
                   status=dict(Counter(r['status'] for r in rows)), arm=dict(Counter(r['arm'] for r in rows)),
                   time_only=dict(Counter(r['time_only_candidates'] for r in rows)),
                   ambiguous_by_time_alone=sorted(f"{r['id']} {r['field']}" for r in rows
                                                  if r['time_only_candidates'] > 1),
                   checks=checks, worker_blobs=worker_blobs, wrapper_blobs=wrapper_blobs,
                   sources={f: dict(run=v[0], commit=v[1], eval_jsonl=v[2], eval_json=v[3], manifest=v[4],
                                    code=f'{v[5]}:{v[6]}') for f, v in SOURCES.items()},
                   selected_side=dict(file=f'{K21[0]}:{K21[1]}', frozen_code=f'{K21_FROZEN[0]}:{K21_FROZEN[1]}'),
                   reproduce='python3 -B -m experiments.claude_e27_05_copied')
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    for r in rows:
        print(f"{r['id']} {r['field']}: {r['status']} | {r['copied_result']} {r['copied_cpu']} | {r['source']} line "
              f"{r['source_line']} | eval.json row {r['eval_json_row']} | digest {r['full_digest_from_manifest_equals_u24_08']}"
              f" | time-only candidates {r['time_only_candidates']} | arm {r['arm'][:12]}")
    bad = [k for k, v in checks.items() if not v]
    print('checks failing:', bad or 'none')
    ok = not bad and all(r['status'] == 'identified' for r in rows)
    print('exit', 0 if ok else 1)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
