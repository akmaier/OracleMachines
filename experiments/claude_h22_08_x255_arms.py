"""H22-08: X255's historical arm names resolved and its W6 cutoff audited from receipts (X260's W6 run, same harness,
added for comparison). Records only.
Aliases: X238's W6 harness (experiments/claude_x238_w6.py) labels its arms 'v7k18a' / 'v7k17'; X255's main() rebinds
them (W.ARMS) to the modules that ran. The binding is read from the module text at its freeze commit and at the commit
that ran (the harness-slice fix, before any measured run), and compared with HEAD; the policy name is the module's
docstring name. Per-call command: X238.call -> python -W ignore -m <module> one <cnf> None <certs> <id>__<label>.
Recount from every W6 receipt (w6/run.jsonl, 3,500 rows): both / candidate only / reference only / neither, by label
(W6 truth: SAT / UNSAT / none), under
  recorded rule   result == 'certified' (the harness's ok())
  strict rule     result == 'certified' and worker CPU <= 10.0 s
02535 is isolated (its rows, replays, both rules). Every certified call above 9.5 s is listed. Checker time: the
harness records the worker's own 'certified' event only; the number of receipts with a checker CPU field is counted
(expected 0) and kept explicit.
Output: experiments/results/h22-08-x255-arms/arms.json.
Run from the repository root: python3 -m experiments.claude_h22_08_x255_arms
Written by Opus (Claude Opus 5.5) for todo.md task H22-08.
"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'h22-08-x255-arms'
RUNS = {'X255': dict(module='experiments/claude_x255_canon_shape_first.py', freeze='d0cc5076b', ran='7c11ba504',
                     w6=R / 'x255-canon-shape-first/w6', candidate='v7k22c', reference='v7k22g'),
        'X260': dict(module='experiments/claude_x260_lazy_split.py', freeze='ad98e86aa', ran='ad98e86aa',
                     w6=R / 'x260-lazy-split/w6', candidate='v7k22e', reference='v7k22g')}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout


def binding(text):
    m = re.search(r"W\.ARMS\.update\((\{[^}]*\})\)", text)
    return eval(m.group(1), {}) if m else None


def policy_of(mod_path, rev):
    t = git('show', f'{rev}:{mod_path}')
    m = re.search(r'\((v7k\d+[a-z]?)\)', t.split('\n\n')[0] + t[:600])
    return m.group(1) if m else None


def recount(rows, rule):
    ok = (lambda x: x['result'] == 'certified') if rule == 'recorded' else (lambda x: x['result'] == 'certified' and x['cpu'] <= 10.0)
    lab = lambda r: 'SAT' if r['truth'] is True else 'UNSAT' if r['truth'] is False else 'none'
    cells = Counter()
    by = {c: Counter() for c in ('both', 'candidate only', 'reference only', 'neither')}
    ids = {c: [] for c in by}
    for r in rows:
        a, b = ok(r['v7k18a']), ok(r['v7k17'])
        c = 'both' if a and b else 'candidate only' if a else 'reference only' if b else 'neither'
        cells[c] += 1
        by[c][lab(r)] += 1
        if c in ('candidate only', 'reference only'):
            ids[c].append(r['id'])
    cand = cells['both'] + cells['candidate only']
    ref = cells['both'] + cells['reference only']
    return dict(candidate=cand, reference=ref, union=cand + cells['reference only'], cells=dict(cells),
                by_label={c: dict(sorted(v.items())) for c, v in by.items()}, ids={k: v for k, v in ids.items() if v})


def main():
    out = {}
    for name, cfg in RUNS.items():
        mod = cfg['module']
        texts = {rev: git('show', f'{rev}:{mod}') for rev in (cfg['freeze'], cfg['ran'], 'HEAD')}
        binds = {rev: binding(t) for rev, t in texts.items()}
        blobs = {rev: git('rev-parse', f'{rev}:{mod}').strip()[:12] for rev in texts}
        harness_blob = {rev: git('rev-parse', f'{rev}:experiments/claude_x238_w6.py').strip()[:12] for rev in (cfg['ran'], 'HEAD')}
        aliases = {}
        for label, m in binds[cfg['ran']].items():
            path = m.replace('.', '/') + '.py'
            aliases[label] = dict(module=m, policy=policy_of(path, cfg['ran']), role='candidate' if label == 'v7k18a' else 'reference',
                                  module_blob_at_run=git('rev-parse', f"{cfg['ran']}:{path}").strip()[:12],
                                  module_blob_at_head=git('rev-parse', f'HEAD:{path}').strip()[:12],
                                  call=f"python -W ignore -m {m} one <W6DIR>/src/<id>.cnf None <WORK>/certs <id>__{label}  (X238.call, RLIMIT_CPU 10 s, no X158_CACHE)")
        rows = [json.loads(l) for l in (cfg['w6'] / 'run.jsonl').read_text().splitlines() if l.strip()]
        reps = [json.loads(l) for l in (cfg['w6'] / 'replay.jsonl').read_text().splitlines() if l.strip()]
        assert len(rows) == 3500 and len({r['id'] for r in rows}) == 3500
        rec, strict = recount(rows, 'recorded'), recount(rows, 'strict')
        over = sorted((r['id'], r['name'], lab, r[lab]['cpu']) for r in rows for lab in ('v7k18a', 'v7k17')
                      if r[lab]['result'] == 'certified' and r[lab]['cpu'] > 9.5)
        r2535 = next(r for r in rows if r['id'] == '02535')
        checker_fields = sum(1 for r in rows for lab in ('v7k18a', 'v7k17') if 'checker_cpu' in r[lab] or 'replay' in r[lab])
        summary = json.loads((cfg['w6'] / 'run.json').read_text())['all_sources']
        out[name] = dict(aliases=aliases, binding_by_commit=binds, module_blob=blobs, harness_blob=harness_blob,
                         binding_unchanged=binds[cfg['freeze']] == binds[cfg['ran']] == binds['HEAD'],
                         recorded=rec, strict=strict,
                         recorded_matches_run_json=(rec['candidate'], rec['reference']) == (summary['v7k18a'], summary['v7k17']),
                         strict_changes={k: (rec[k], strict[k]) for k in ('candidate', 'reference', 'union') if rec[k] != strict[k]},
                         certified_over_9_5=over, certified_over_10=[x for x in over if x[3] > 10.0],
                         isolate_02535=dict(name=r2535['name'], truth=r2535['truth'], v7k18a=r2535['v7k18a'], v7k17=r2535['v7k17'],
                                            replays=[x for x in reps if x['id'] == '02535'],
                                            recorded={lab: r2535[lab]['result'] == 'certified' for lab in ('v7k18a', 'v7k17')},
                                            strict={lab: r2535[lab]['result'] == 'certified' and r2535[lab]['cpu'] <= 10.0 for lab in ('v7k18a', 'v7k17')}),
                         checker_time=dict(receipts=2 * len(rows), with_checker_cpu_or_replay_field=checker_fields,
                                           note='the W6 harness records the worker\'s own final event only; no independent checker ran, so checker CPU is missing for every call'),
                         replays=dict(changed=sorted({x['id'] for x in reps}), calls=len(reps)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'arms.json').write_text(json.dumps(out, indent=1) + '\n')
    for k, v in out.items():
        print(k, json.dumps({x: v[x] for x in ('aliases', 'binding_unchanged', 'recorded', 'strict', 'recorded_matches_run_json', 'strict_changes', 'certified_over_10', 'isolate_02535', 'checker_time')}, indent=1)[:4000])


if __name__ == '__main__':
    main()
