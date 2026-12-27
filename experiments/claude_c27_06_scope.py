"""C27-06: the exact scope of the joint exit and receipt count.
The 282 qualifying (in-budget) positions on checked originals are partitioned by their I26-02 receipt relation into
246 with a verified record for the selected files (213 from the same call, 33 from another call with identical
bytes), six with a verified record for different files and 30 without a verified record. The 38 exit records
(B27-03 exits.csv) are intersected with the 282 by position, never by original or input digest.
For the two clean over-budget exits, every field that the records verify is listed (return code, signal, final event,
digest binding, answer, clock and checker reading); their receipt coverage is reported as unknown, because I26-02
relates only the 282.
Controls on in-memory copies keep the input and change the call: a clean exit moved to a call of the same original
that has a same-call receipt (positive: the joint count becomes 1); moved to another call of the same original
without a receipt, and to a call of the same original outside the 282 (negative: 0); and the join by original
instead of by position (shows what an input-level join would claim).
Outputs: experiments/results/c27-06-scope/{positions.csv, exits.csv, summary.json, controls.json}
Run from the repository root:  python3 -B -m experiments.claude_c27_06_scope
Written by Opus (Claude Opus 5.5) for todo.md task C27-06.
"""
from collections import Counter, defaultdict
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'c27-06-scope'
PINS = {'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'b27-03-ledger/exits.csv': '5635b984db9feb43459f6e94de81b4892ace8ec7b3026d53bd74f54cc75a21d5'}
SAME = 'verified, selected files, selected call'
OTHER = 'verified, selected files, another call with identical bytes'
DIFF = 'verified, different files'
NONE = 'no verified record'
PART = {SAME: 'verified, selected files', OTHER: 'verified, selected files', DIFF: 'verified, different files',
        NONE: 'no verified record'}


def load():
    d = {}
    for p, h in PINS.items():
        b = (R / p).read_bytes()
        assert sha256(b).hexdigest() == h, p
        d[p] = list(csv.DictReader(io.StringIO(b.decode())))
    return d


ANSWER = {'True': 'SAT', 'False': 'UNSAT'}  # B27-03 exits.csv: the record's boolean answer (satisfiable)


def clean(e):
    return e['state'] == 'clean' and ANSWER.get(e['answer']) == e['verdict']


def joint(I, E, by='position'):
    """Calls (or originals) holding both a verified receipt for the selected files and a clean exit."""
    if by == 'position':
        return sorted(e['position'] for e in E if clean(e) and e['position'] in I
                      and I[e['position']]['relation'] in (SAME, OTHER))
    rec = {r['id'] for r in I.values() if r['relation'] in (SAME, OTHER)}
    return sorted({e['id'] for e in E if clean(e) and e['in_budget_checked'] == 'True' and e['id'] in rec})


def main():
    d = load()
    P = {p['position']: p for p in d['i26-01-log-sections/positions.csv']}
    I = {r['position']: r for r in d['i26-02-verified-vs-selected/positions.csv']}
    E = d['b27-03-ledger/exits.csv']
    J = {j['id']: j for j in d['j26-02-selected-times/originals.csv']}
    assert len(I) == 282 and len(E) == 38
    fit = {k for k, p in P.items() if p['in_312'] == 'True' and p['cls'] == 'fit'}
    assert fit == set(I), 'I26-02 positions differ from the I26-01 fit positions on checked originals'
    # partition of the 282
    part = defaultdict(list)
    for k, r in I.items():
        part[PART[r['relation']]].append(r)
    parts = {}
    for name, rs in sorted(part.items()):
        c = Counter(r['verdict'] for r in rs)
        parts[name] = dict(positions=len(rs), SAT=c['SAT'], UNSAT=c['UNSAT'], originals=len({r['id'] for r in rs}),
                           by_relation=dict(Counter(r['relation'] for r in rs)))
    assert sum(v['positions'] for v in parts.values()) == 282
    # the 38 exit records by position
    erows = []
    for e in E:
        r = I.get(e['position'])
        p = P[e['position']]
        erows.append(dict(position=e['position'], id=e['id'], verdict=e['verdict'], cls=p['cls'], state=e['state'],
                          returncode=e['returncode'], signal=e['signal'], final_event=e['final_event'],
                          digest_bound=e['digest_bound'], answer=ANSWER.get(e['answer'], 'none'), in_282=r is not None,
                          partition=PART[r['relation']] if r else 'outside the 282 (receipt coverage unknown)',
                          relation=r['relation'] if r else '', selected=J[e['id']]['timing_call'] == e['position']
                          if e['id'] in J else False))
    inter = Counter((x['partition'], x['state']) for x in erows)
    in282 = [x for x in erows if x['in_282']]
    # the two clean over-budget exits
    over = []
    for x in erows:
        if x['state'] == 'clean' and x['cls'] == 'over':
            p = P[x['position']]
            over.append(dict(id=x['id'], verdict=x['verdict'], position=x['position'], returncode=x['returncode'],
                             signal=x['signal'] or 'none', final_event=x['final_event'],
                             digest_bound=x['digest_bound'], answer=x['answer'], clock_field=p['clock_field'],
                             clock=p['clock'], checker_cpu=p['checker_cpu'],
                             clock_plus_checker=p['clock_plus_checker'], arm=p['arm'],
                             receipt='unknown: outside the 282 that I26-02 relates; no receipt relation exists '
                                     'for this call, which is not evidence of absence'))
    base = joint(I, E)
    by_original = joint(I, E, by='original')
    # controls: same input (original), different call
    e0 = next(e for e in E if clean(e) and e['in_budget_checked'] == 'True')
    i0 = e0['id']
    same_call_receipt = sorted(k for k, r in I.items() if r['id'] == i0 and r['relation'] == SAME)
    no_receipt = sorted(k for k, r in I.items() if r['id'] == i0 and r['relation'] == NONE and k != e0['position'])
    outside = sorted(k for k, p in P.items() if (p['row_key'] == i0) and k not in I)

    def moved(to):
        EE = copy.deepcopy(E)
        x = next(e for e in EE if e['position'] == e0['position'])
        x['position'] = to
        return joint(I, EE)

    controls = dict(
        original=i0, exit_position=e0['position'], exit_relation=I[e0['position']]['relation'],
        controls={
            'unchanged': dict(to=e0['position'], joint=moved(e0['position']), expected=0),
            'positive: exit moved to a call of the same original with a same-call receipt':
                dict(to=same_call_receipt[0], joint=moved(same_call_receipt[0]), expected=1),
            'negative: exit moved to another call of the same original without a receipt':
                dict(to=no_receipt[0], joint=moved(no_receipt[0]), expected=0),
            'negative: exit moved to a call of the same original outside the 282':
                dict(to=outside[0], cls=P[outside[0]]['cls'], joint=moved(outside[0]), expected=0),
        },
        join_by_original_instead_of_position=dict(
            originals=by_original, count=len(by_original),
            reading='each of these originals has a clean exit on one call and a verified receipt on another; an '
                    'input-level join would count them, a call-level join counts 0'))
    for v in controls['controls'].values():
        v['detected_as_expected'] = len(v['joint']) == v['expected']
    summary = dict(task='C27-06', qualifying_positions=282, partition=parts,
                   exit_records=len(E), exits_in_282=len(in282),
                   exits_by_partition_and_state={f'{a} | {b}': n for (a, b), n in sorted(inter.items())},
                   exits_in_282_detail=[dict(position=x['position'], id=x['id'], state=x['state'],
                                             relation=x['relation']) for x in in282],
                   exits_on_selected_calls=sum(x['selected'] for x in erows),
                   joint_receipt_and_clean_exit_by_call=len(base),
                   clean_over_budget_exits=over)
    OUT.mkdir(parents=True, exist_ok=True)
    pos_rows = [dict(position=k, id=r['id'], verdict=r['verdict'], relation=r['relation'], partition=PART[r['relation']],
                     exit_record=next((e['state'] for e in E if e['position'] == k), ''),
                     selected=J[r['id']]['timing_call'] == k) for k, r in sorted(I.items())]
    for name, rows in (('positions.csv', pos_rows), ('exits.csv', erows)):
        with (OUT / name).open('w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(controls, indent=1, sort_keys=True) + '\n')
    for k, v in summary.items():
        print(k, json.dumps(v)[:900])
    print(json.dumps(controls, indent=1))
    ok = all(v['detected_as_expected'] for v in controls['controls'].values()) and len(base) == 0
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
