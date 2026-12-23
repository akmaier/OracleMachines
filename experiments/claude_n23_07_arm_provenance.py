"""N23-07: provenance of the 42 arm readings of M23-09's 26 success records, decided by each producer's code, not by
equal CPU readings.
Per record file the producer module (and the runner it delegates to) is fixed below with code evidence; each evidence
snippet must occur in the module source at the pin (checked, or the audit fails):
  documented execution   the producer starts a worker per arm in a subprocess and stores the worker's own reported CPU
                         (the child's process_time(), copied from its final event; 10.0 / the limit on a kill);
  documented copy        the producer starts no worker and copies the arm from an earlier result file; the source row
                         is re-read and the copied value compared with it (equal, or 'value differs from source');
  unknown identity       neither can be shown from the code.
A reading-less arm (Y3: result copied from X105's ledger, no CPU field) is a documented copy with no CPU.
Arm labels: in X232, X248, X255 and X260 the keys 'v7k17' / 'v7k18a' are inherited from X238's runner and name other
workers; the worker module behind each key is recorded from the code. X238 and X238/b are two separate runs.
Comparison: M23-09's rule (an arm is a copy when an earlier record's arm has the same CPU and a compatible result).
Controls on in-memory copies of the readings: equal-time independent records (X149's v7k set to X238's 9.987, both
documented executions) and a rounded copy (D21-10's copied 9.987 written as 9.99). The code-based class must not
change for either; M23-09's rule is shown beside it.
Output: experiments/results/n23-07-arm-provenance/provenance.json.
Run from the repository root: python3 -m experiments.claude_n23_07_arm_provenance
Written by Opus (Claude Opus 5.5) for todo.md task N23-07.
"""
from collections import Counter
import copy
import json
from pathlib import Path
import subprocess

R = Path('experiments/results')
OUT = R / 'n23-07-arm-provenance'
PIN = 'ee1cb1eceb6acfd74f6adc1bf145d6aae09e5282'
X238 = 'experiments/claude_x238_w6.py'
CHILD_CPU = "cpu=fin['cpu']"
EXEC = 'documented execution'
COPY = 'documented copy'
# file -> producer, runner, evidence snippets (module path -> snippets), class, worker module per arm key (where relabelled)
PRODUCERS = {
    'ab8-complement/run.jsonl': ('experiments/claude_ab8_complement.py', None, {'experiments/claude_ab8_complement.py': ["'experiments.claude_ab8_complement', 'one'", 'ThreadPoolExecutor']}, EXEC, None),
    'x1-one-clock/run.jsonl': ('experiments/claude_x1_one_clock.py', None, {'experiments/claude_x1_one_clock.py': ["'experiments.claude_x1_one_clock', 'one'", "cpu=fin['cpu']"]}, EXEC, None),
    'y4-complement/run.jsonl': ('experiments/claude_y4_complement.py', None, {'experiments/claude_y4_complement.py': ["'experiments.claude_y4_complement', 'one'", 'def call(arm, cnf_path, d)']}, EXEC, None),
    'aa1-w6-transfer/run.jsonl': ('experiments/claude_aa1_w6_transfer.py', None, {'experiments/claude_aa1_w6_transfer.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x149-v7k-w6/run.jsonl': ('experiments/claude_x149_v7k_w6.py', None, {'experiments/claude_x149_v7k_w6.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x171-v7k10-w6/run.jsonl': ('experiments/claude_x171_v7k10_w6.py', None, {'experiments/claude_x171_v7k10_w6.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x175-v7k11/w6/run.jsonl': ('experiments/claude_x175_w6.py', None, {'experiments/claude_x175_w6.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x191-tree-decline/run.jsonl': ('experiments/claude_x191_tree_decline.py', 'experiments/claude_x125_policy_v7i.py',
                                    {'experiments/claude_x191_tree_decline.py': ['V7J.call_full('], 'experiments/claude_x125_policy_v7i.py': ['subprocess.run(', CHILD_CPU]}, EXEC, None),
    'x194-w6/run.jsonl': ('experiments/claude_x194_w6.py', None, {'experiments/claude_x194_w6.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x201-v7k12/w6/run.jsonl': ('experiments/claude_x201_w6.py', None, {'experiments/claude_x201_w6.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x214-v7k14/w6/run.jsonl': ('experiments/claude_x214_w6.py', None, {'experiments/claude_x214_w6.py': ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x238-v7k18a/w6/run.jsonl': ('experiments/claude_x238_w6.py', None, {X238: ['subprocess.run([sys.executable', CHILD_CPU]}, EXEC, None),
    'x238-v7k18a/b/w6/run.jsonl': ('experiments/claude_x238b_v7k18b.py', X238,
                                   {'experiments/claude_x238b_v7k18b.py': ["W.ARMS['v7k18a'] = 'experiments.claude_x238b_v7k18b'", "W.OUT = Path('experiments/results/x238-v7k18a/b/w6')"], X238: [CHILD_CPU]},
                                   EXEC, {'v7k18a': 'experiments.claude_x238b_v7k18b'}),
    'x232-bubble-pre/w6/run.jsonl': ('experiments/claude_x232_bubble_pre.py', X238,
                                     {'experiments/claude_x232_bubble_pre.py': ["'v7k18a': 'experiments.claude_x232_bubble_pre'", "'v7k17': 'experiments.claude_x240_v7k19'", "W.OUT = Path('experiments/results/x232-bubble-pre/w6')"], X238: [CHILD_CPU]},
                                     EXEC, {'v7k18a': 'experiments.claude_x232_bubble_pre', 'v7k17': 'experiments.claude_x240_v7k19'}),
    'x248-gate-slice/w6/run.jsonl': ('experiments/claude_x248_gate_slice.py', X238,
                                     {'experiments/claude_x248_gate_slice.py': ["W.ARMS.update({'v7k18a': 'experiments.claude_x248_gate_slice', 'v7k17': 'experiments.claude_x247_v7k21b'})"], X238: [CHILD_CPU]},
                                     EXEC, {'v7k18a': 'experiments.claude_x248_gate_slice', 'v7k17': 'experiments.claude_x247_v7k21b'}),
    'x255-canon-shape-first/w6/run.jsonl': ('experiments/claude_x255_canon_shape_first.py', X238,
                                            {'experiments/claude_x255_canon_shape_first.py': ["W.ARMS.update({'v7k18a': 'experiments.claude_x255_canon_shape_first', 'v7k17': 'experiments.claude_x248_gate_slice'})"], X238: [CHILD_CPU]},
                                            EXEC, {'v7k18a': 'experiments.claude_x255_canon_shape_first', 'v7k17': 'experiments.claude_x248_gate_slice'}),
    'x260-lazy-split/w6/run.jsonl': ('experiments/claude_x260_lazy_split.py', X238,
                                     {'experiments/claude_x260_lazy_split.py': ["W.ARMS.update({'v7k18a': 'experiments.claude_x260_lazy_split', 'v7k17': 'experiments.claude_x248_gate_slice'})"], X238: [CHILD_CPU]},
                                     EXEC, {'v7k18a': 'experiments.claude_x260_lazy_split', 'v7k17': 'experiments.claude_x248_gate_slice'}),
    'd21-10-x251-misses/run.json': ('experiments/claude_d21_10_x251_misses.py', None,
                                    {'experiments/claude_d21_10_x251_misses.py': ["jl('x238-v7k18a/w6/run.jsonl')", "x238_v7k18a_cpu=x238[i]['v7k18a']['cpu']"]}, COPY, None),
    'y3-identity-join/x105-joined.jsonl': ('experiments/claude_y3_identity_join.py', None,
                                           {'experiments/claude_y3_identity_join.py': ["open('experiments/results/x105-policy-v7/run.jsonl')", "result=r['x105']['result']"]}, COPY, None),
}
COPY_SOURCE = {('d21-10-x251-misses/run.json', 'x238_v7k18a'): ('x238-v7k18a/w6/run.jsonl', 'v7k18a')}
NO_WORKER = {'experiments/claude_d21_10_x251_misses.py', 'experiments/claude_y3_identity_join.py'}


def src(path):
    return subprocess.run(['git', 'show', f'{PIN}:{path}'], capture_output=True, text=True, check=True).stdout


def evidence():
    out = {}
    for f, (prod, runner, snippets, cls, relabel) in PRODUCERS.items():
        found = {p: {s: s in src(p) for s in ss} for p, ss in snippets.items()}
        assert all(all(v.values()) for v in found.values()), (f, found)
        if prod in NO_WORKER:
            assert 'subprocess' not in src(prod) and 'Popen' not in src(prod), prod
        commit = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%h %as', '--', f'experiments/results/{f}'], capture_output=True, text=True).stdout.split()
        out[f] = dict(producer=prod, runner=runner, cls=cls, evidence=found, relabel=relabel, first_commit=' '.join(commit[-2:]) if commit else None,
                      starts_workers=prod not in NO_WORKER)
    return out


def arms(records):
    rows = []
    for k, r in enumerate(records):
        f = r['file'].split('experiments/results/')[1]
        for a, v in r['arms'].items():
            rows.append(dict(record=k, file=f, at=r['at'], w6_id=r['w6_id'], commit=r['first_commit'][1], arm=a, cpu=v.get('cpu'), result=v.get('result'),
                             m23_09=v.get('identity')))
    return rows


def classify(rows, ev):
    out = []
    for x in rows:
        e = ev[x['file']]
        worker = (e['relabel'] or {}).get(x['arm'])
        if e['cls'] == EXEC:
            cls, detail = EXEC, f"worker {worker} (key '{x['arm']}' inherited from X238's runner)" if worker else 'worker reported its own CPU'
        elif (x['file'], x['arm']) in COPY_SOURCE:
            sf, sa = COPY_SOURCE[(x['file'], x['arm'])]
            line = next(l for i, l in enumerate((R / sf).read_text().splitlines(), 1) if json.loads(l)['id'] == x['w6_id'])
            v = json.loads(line)[sa]['cpu']
            cls = COPY if v == x['cpu'] else COPY + ', value differs from source'
            detail = f'copied from {sf} {sa} (source cpu {v})'
        elif e['cls'] == COPY:
            cls, detail = COPY + ' (result only, no CPU)', 'X105 ledger result copied; no CPU field'
        else:
            cls, detail = 'unknown identity', None
        out.append(dict(x, provenance=cls, detail=detail))
    return out


def m23_09_rule(rows):
    """an arm is a copy when an earlier record's arm (by first commit, then position) has the same CPU and a compatible result"""
    order = sorted(range(len(rows)), key=lambda i: (rows[i]['commit'], rows[i]['record']))
    seen, out = [], {}
    for i in order:
        x = rows[i]
        if x['cpu'] is None:
            out[i] = 'no CPU reading'
        elif any(s['cpu'] == x['cpu'] and s['record'] != x['record'] and str(x['result']).startswith(str(s['result'])) for s in seen):
            out[i] = 'copy'
        else:
            out[i] = 'independent execution'
        seen.append(x)
    return [out[i] for i in range(len(rows))]


def main():
    records = json.loads((R / 'm23-09-success-trace/trace.json').read_bytes())['records']
    ev = evidence()
    rows = classify(arms(records), ev)
    assert len(rows) == 42
    rule = m23_09_rule(rows)
    for x, r in zip(rows, rule):
        x['m23_09_rule_recomputed'] = r

    def control(name, f, target):
        c = copy.deepcopy(arms(records))
        f(c)
        cls = classify(c, ev)
        rr = m23_09_rule(c)
        t = [dict(file=x['file'], arm=x['arm'], cpu=x['cpu'], provenance=x['provenance'], cpu_rule=r) for x, r in zip(cls, rr) if (x['file'], x['arm']) in target]
        changed = [dict(file=x['file'], arm=x['arm'], provenance=x['provenance']) for x, b in zip(cls, rows) if x['provenance'] != b['provenance']]
        return dict(control=name, targets=t, provenance_changed=changed)
    eq = ('x238-v7k18a/w6/run.jsonl', 'v7k18a')
    fx = [control('equal-time independent records: X149 v7k set to 9.987 (X238 v7k18a)',
                  lambda c: next(x for x in c if (x['file'], x['arm']) == ('x149-v7k-w6/run.jsonl', 'v7k')).update(cpu=9.987),
                  {('x149-v7k-w6/run.jsonl', 'v7k'), eq, ('d21-10-x251-misses/run.json', 'x238_v7k18a')}),
          control('rounded copy: D21-10 x238_v7k18a written as 9.99',
                  lambda c: next(x for x in c if x['file'] == 'd21-10-x251-misses/run.json').update(cpu=9.99),
                  {('d21-10-x251-misses/run.json', 'x238_v7k18a'), eq})]
    summ = dict(pin=PIN, records=len(records), arms=len(rows), files=len(ev),
                provenance=dict(Counter(x['provenance'] for x in rows)),
                by_input={w: dict(Counter(x['provenance'] for x in rows if x['w6_id'] == w)) for w in sorted({x['w6_id'] for x in rows})},
                m23_09_vs_code={f'{a} / {b}': n for (a, b), n in sorted(Counter((x['m23_09'], x['provenance']) for x in rows).items())},
                m23_09_rule_recomputed_equals_stored=all(
                    (x['m23_09'] == 'copy') == (x['m23_09_rule_recomputed'] == 'copy') for x in rows),
                relabelled_keys={f: e['relabel'] for f, e in ev.items() if e['relabel']},
                x238_link=dict(copy=next(x for x in rows if x['file'] == 'd21-10-x251-misses/run.json'),
                               producer=ev['d21-10-x251-misses/run.json']),
                x238_a_vs_b=[dict(arm=x['arm'], file=x['file'], cpu=x['cpu'], detail=x['detail']) for x in rows if x['file'].startswith('x238-v7k18a/')],
                near_equal_independent=[(x['file'], x['arm'], x['cpu']) for x in rows if x['provenance'] == EXEC and any(
                    y is not x and y['provenance'] == EXEC and y['cpu'] is not None and x['cpu'] is not None and abs(y['cpu'] - x['cpu']) <= 0.002 for y in rows)],
                controls=fx)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'provenance.json').write_text(json.dumps(dict(summary=summ, producers=ev, arms=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
