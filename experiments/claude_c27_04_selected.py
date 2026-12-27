"""C27-04: observations of the selected group, recounted directly from the 480 positions.
For each of the 215 timed originals the selected position is J26-02's timing_call, a row of I26-01 positions.csv.
The selected group is every position of that original with the selected position's log, section and recorded arm;
a missing arm is its own value, never a wildcard. Per original: positions anywhere, positions in the selected group,
their outcomes, whether the arm is recorded.
Compared: one observation anywhere, repeats anywhere, one observation in the selected group, repeats in the selected
group, with SAT / UNSAT splits and the IDs and outcomes of every repeated selected group.
Key sensitivity: the same counts with the arm dropped, the section dropped, both dropped, and with a missing arm
treated as a wildcard; every original whose reading changes is listed. A reading that changes is reported, never
absorbed.
Cross-checks: the 08:00 review's audit.json and B27-04's originals.csv (both pinned).
Outputs: experiments/results/c27-04-selected/{originals.csv, summary.json}
Run from the repository root:  python3 -B -m experiments.claude_c27_04_selected
Written by Opus (Claude Opus 5.5) for todo.md task C27-04.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'c27-04-selected'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'cnf-opus-dec27-morning-review/audit.json': 'd0328f8e1a366fc4f2f31e9ee280d896dcd5cc208fa6dda3c47c6d44c5b68cd4',
        'b27-04-mixed/originals.csv': 'aff7912a9b267a074b09779a7debf289207bab4e74a96546ae785ecd6513a4a0'}
KEYS = {'log, section, arm (selected group)': ('log', 'section', 'arm'), 'arm dropped': ('log', 'section'),
        'section dropped': ('log', 'arm'), 'arm and section dropped': ('log',)}


def load():
    d = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        if h:
            assert sha256(b).hexdigest() == h, p
        d[p] = b
    return d


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode())))


def sp(ids, verdict):
    c = Counter(verdict[i] for i in ids)
    return dict(total=len(ids), SAT=c['SAT'], UNSAT=c['UNSAT'])


def main():
    d = load()
    P = table(d['i26-01-log-sections/positions.csv'])
    J = table(d['j26-02-selected-times/originals.csv'])
    assert len(P) == 480
    by_digest = {j['source']: j['id'] for j in J}
    pos = {p['position']: p for p in P}
    by_id = defaultdict(list)
    for p in P:
        if p['in_312'] == 'True':
            by_id[p['row_key'] or by_digest[p['digest']]].append(p)
    verdict = {j['id']: j['verdict'] for j in J}
    timed = [j for j in J if j['timing_category'] == 'within 10 s']
    assert len(timed) == 215
    rows, readings = [], defaultdict(dict)
    for j in timed:
        i, s = j['id'], pos[j['timing_call']]
        assert (s['row_key'] or by_digest[s['digest']]) == i and s['cls'] == 'fit'
        ps = by_id[i]
        for name, key in KEYS.items():
            g = [p for p in ps if all(p[k] == s[k] for k in key)]
            readings[name][i] = g
        wild = [p for p in ps if p['log'] == s['log'] and p['section'] == s['section']
                and (p['arm'] == s['arm'] or '' in (p['arm'], s['arm']))]
        readings['missing arm as a wildcard'][i] = wild
        g = readings['log, section, arm (selected group)'][i]
        rows.append(dict(id=i, verdict=verdict[i], selected=j['timing_call'], log=s['log'], section=s['section'],
                         arm=s['arm'] or '(not recorded)', arm_recorded=bool(s['arm']), positions_anywhere=len(ps),
                         outcomes_anywhere=json.dumps(dict(sorted(Counter(p['cls'] for p in ps).items()))),
                         logs_anywhere=len({p['log'] for p in ps}), in_selected_group=len(g),
                         outcomes_in_group=json.dumps(dict(sorted(Counter(p['cls'] for p in g).items()))),
                         group_without_arm=len(readings['arm dropped'][i]),
                         group_without_section=len(readings['section dropped'][i]),
                         group_with_wildcard_arm=len(wild)))
    one_any = [r['id'] for r in rows if r['positions_anywhere'] == 1]
    rep_any = [r['id'] for r in rows if r['positions_anywhere'] > 1]
    one_sel = [r['id'] for r in rows if r['in_selected_group'] == 1]
    rep_sel = [r['id'] for r in rows if r['in_selected_group'] > 1]
    one_here_more_elsewhere = [r['id'] for r in rows if r['in_selected_group'] == 1 and r['positions_anywhere'] > 1]
    seven = {r['id']: dict(verdict=r['verdict'], log=r['log'], section=r['section'], arm=r['arm'],
                           arm_recorded=r['arm_recorded'], outcomes=json.loads(r['outcomes_in_group']),
                           positions_anywhere=r['positions_anywhere']) for r in rows if r['in_selected_group'] > 1}
    sens = {}
    base = readings['log, section, arm (selected group)']
    for name, g in readings.items():
        reps = [i for i in g if len(g[i]) > 1]
        changed = sorted(i for i in g if len(g[i]) != len(base[i]))
        mixed = [i for i in g if {p['cls'] for p in g[i]} - {'fit'}]
        sens[name] = dict(one_observation=sp([i for i in g if len(g[i]) == 1], verdict), repeated=sp(reps, verdict),
                          repeated_with_a_failure=sp(mixed, verdict),
                          changed_from_selected_group={i: f'{len(base[i])} -> {len(g[i])}' for i in changed})
    missing_arm = dict(selected_positions_without_arm=sp([r['id'] for r in rows if not r['arm_recorded']], verdict),
                       all_positions_without_arm=sum(not p['arm'] for p in P),
                       repeated_selected_groups_without_arm=sorted(i for i in seven if not seven[i]['arm_recorded']))
    # cross-checks
    audit = json.loads(d['cnf-opus-dec27-morning-review/audit.json'])
    b4 = {r['id']: r for r in table(d['b27-04-mixed/originals.csv'])}
    cross = dict(
        review_208=audit['selected_condition_seen_once'] == sp(one_sel, verdict),
        review_199=audit['one_observation'] == sp(one_any, verdict),
        review_seven=sorted(audit['repeated_selected_conditions']) == sorted(seven) and all(
            audit['repeated_selected_conditions'][i]['outcomes'] == seven[i]['outcomes']
            and audit['repeated_selected_conditions'][i]['arm_recorded'] == seven[i]['arm_recorded'] for i in seven),
        b27_04_positions=all(int(b4[r['id']]['positions']) == r['positions_anywhere'] for r in rows if r['id'] in b4))
    summary = dict(task='C27-04', timed=sp([r['id'] for r in rows], verdict),
                   one_observation_anywhere=sp(one_any, verdict), repeats_anywhere=sp(rep_any, verdict),
                   one_observation_in_selected_group=sp(one_sel, verdict),
                   of_which_more_positions_elsewhere=dict(sp(one_here_more_elsewhere, verdict),
                                                          ids=sorted(one_here_more_elsewhere)),
                   repeats_in_selected_group=dict(sp(rep_sel, verdict)), seven=seven, missing_arm=missing_arm,
                   key_sensitivity=sens, cross_checks=cross)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'originals.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r['id']))
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    for k in ('one_observation_anywhere', 'repeats_anywhere', 'one_observation_in_selected_group',
              'of_which_more_positions_elsewhere', 'repeats_in_selected_group'):
        print(k, {x: summary[k][x] for x in ('total', 'SAT', 'UNSAT')})
    for i, v in sorted(seven.items()):
        print('  ', i, v)
    print('missing arm', missing_arm)
    for k, v in sens.items():
        print(k, v['one_observation'], v['repeated'], 'mixed', v['repeated_with_a_failure'], 'changed',
              v['changed_from_selected_group'])
    print('cross-checks', cross)
    return 0 if all(cross.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
