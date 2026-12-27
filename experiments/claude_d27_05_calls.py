"""D27-05: the two call-based ledger rows recounted from the selection, serial and pair records.
Rows (B27-03 ledger, traced to their key only by C27-03):
  comparisons of the selected calls                          215  copied 4, missing 199, paired 3, unpaired 9
  selected, serial and paired positions, united by identity   332  selected 215, serial 16, pair sides 120
Sources read here:
  selection   J26-02 timing_call (215 positions) and its timing field ('within 10 s, serial': 16)
  serial      L26-02 observations.csv (mode serial) as a second, separately written list of the serial calls
  raw rows    the eight timing logs read directly from Git history at the commits pinned in the C27-07 manifest
              (git show; jsonl line N, or a JSON path $.a.b[N]); each of the 480 I26-01 positions is resolved to
              its raw row, and its arm is checked against I26-01
  identity    I26-01 log, section and digest of each position (the raw rows carry ids, not digests)
Pairs are rebuilt from the raw 'pair' field: rows of one log section on one digest with the same pair index; a pair
is explicit when it has exactly two rows on two different arms. The rebuilt sides are compared with I26-04 rows.csv.
The comparator of each selected call follows the H26-07 rule as K26-04 states it, applied to the raw rows read here:
another arm on the same digest in the same log section (paired if exactly one shares the call's pair index, otherwise
unpaired), else comparator fields copied into the row (ag1, ag1_cpu, ag1_route, r19_08, t19_24), else missing. The
result is compared per call with K26-04 selected.csv.
The union is taken by exact position; overlaps are listed by call. Counts that rest on a rule or a label rather than
on a raw record (the comparator rule for calls without an arm, the meaning of copied fields) are listed as
unresolved.
Outputs: experiments/results/d27-05-calls/{calls.csv, union.csv, summary.json}
Run from the repository root with Git history available:  python3 -B -m experiments.claude_d27_05_calls   (seconds)
Written by Opus (Claude Opus 5.5) for todo.md task D27-05.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import sys

R = Path('experiments/results')
OUT = R / 'd27-05-calls'
LOGS = {  # log path under experiments/results: commit (from experiments/results/c27-07-isolated/manifest.json)
    'k20-20-exit-records/runs.jsonl': '04466ac3d35db96c4b22fa077e583b23905baa88',
    'd17-01-ag1-repeats/runs.jsonl': '13f524a015504e54e609ef97d37420d3c8a1651b',
    'r19-02-low-load/runs.jsonl': '19d14586c7ccac88ba0ae10579bbf3035d2db42f',
    't19-15-23/run.json': 'ad0395385ad6c82817a9aa701c167d4eb73717df',
    's19-02-quiet/runs.jsonl': 'ce3bc2e987367f930146bf3cd98e277ea45cd9a2',
    'k20-21-r1908-fresh/run.json': 'da8e5cc9fed0d7f7073bed072a8b6f041ea6be11',
    'd17-02-budget/runs.jsonl': 'e98aae10d9d631654502a584f78b2e43dd9fdbb3',
    'k20-22-replay-cpu/run.json': 'e990a4ff9799b7017b18f1826ffc8bf05003560a',
}
INPUTS = ('i26-01-log-sections/positions.csv', 'j26-02-selected-times/originals.csv',
          'l26-02-categories/observations.csv', 'i26-04-explicit-pairs/rows.csv', 'k26-04-eligibility/selected.csv',
          'u24-08-archive-table/archive_table.csv', 'b27-03-ledger/ledger.csv', 'c27-07-isolated/manifest.json')
COPIED = ('ag1', 'ag1_cpu', 'ag1_route', 'r19_08', 't19_24')


def table(rel):
    return list(csv.DictReader(io.StringIO((R / rel).read_text())))


def history():
    revs = set(json.loads((R / 'c27-07-isolated/manifest.json').read_text())['revisions'])
    out, blobs = {}, {}
    for log, commit in LOGS.items():
        assert f'{commit}:experiments/results/{log}' in revs, log
        b = subprocess.run(['git', 'show', f'{commit}:experiments/results/{log}'], capture_output=True,
                           check=True).stdout
        blobs[log] = sha256(b).hexdigest()
        out[log] = b.decode()
    return out, blobs


def resolve(position, text):
    log, rest = position.split(' ', 1)
    m = re.fullmatch(r'line (\d+) \$', rest)
    if m:
        return json.loads(text.splitlines()[int(m[1]) - 1])
    v = json.loads(text)
    assert rest.startswith('$')
    for name, idx in re.findall(r'\.([^.\[]+)|\[(\d+)\]', rest[1:]):
        v = v[name] if name else v[int(idx)]
    return v


def main():
    pins = {k: sha256((R / k).read_bytes()).hexdigest() for k in INPUTS}
    texts, blobs = history()
    pos = {p['position']: p for p in table(INPUTS[0])}
    assert len(pos) == 480
    raw = {p: resolve(p, texts[pos[p]['log']]) for p in pos}
    arm_mismatch = sorted(p for p in pos if (raw[p].get('arm') or '') != pos[p]['arm'])
    archive = {r['source']: r for r in table('u24-08-archive-table/archive_table.csv')}

    # selection and serial
    j = table(INPUTS[1])
    selected = {r['timing_call']: r for r in j if r['timing_call']}
    serial_j = {r['timing_call'] for r in j if r['timing'] == 'within 10 s, serial'}
    serial_l = {o['call'] for o in table(INPUTS[2]) if o['call'] and o['mode'] == 'serial'}
    assert len(selected) == 215

    # explicit pairs rebuilt from the raw pair field
    groups = defaultdict(list)
    for p in pos:
        if raw[p].get('pair') is not None:
            groups[pos[p]['log'], pos[p]['section'], pos[p]['digest'], raw[p]['pair']].append(p)
    explicit = {k: v for k, v in groups.items() if len(v) == 2 and len({raw[q].get('arm') for q in v}) == 2}
    odd = {f'{k[0]} {k[1]} {k[2][:16]} pair {k[3]}': v for k, v in groups.items() if k not in explicit}
    sides = {p for v in explicit.values() for p in v}
    i4 = {r['position'] for r in table(INPUTS[3])}

    # comparators of the selected calls
    k4 = {r['selected']: r for r in table(INPUTS[4])}
    calls = []
    for at, s in sorted(selected.items(), key=lambda x: x[1]['id']):
        p, call = pos[at], raw[at]
        same_place = [q for q in pos if q != at and (pos[q]['log'], pos[q]['section'], pos[q]['digest']) ==
                      (p['log'], p['section'], p['digest'])]
        others = [q for q in same_place if raw[q].get('arm') != call.get('arm')]
        comp = ''
        if others and call.get('pair') is not None:
            same = [q for q in others if raw[q].get('pair') == call['pair']]
            kind, comp = ('paired', same[0]) if len(same) == 1 else ('unpaired', '')
        elif others:
            kind = 'unpaired'
        elif any(f in call for f in COPIED):
            kind = 'copied'
        else:
            kind = 'missing'
        unresolved = []
        if not call.get('arm') and same_place:
            unresolved.append('no arm recorded, and other rows in the same section on the digest lack one too')
        if kind == 'copied':
            unresolved.append('copied fields name a call in another run, which is not identified')
        calls.append(dict(
            id=s['id'], verdict=s['verdict'], selected=at, log=p['log'], section=p['section'],
            arm=call.get('arm') or '', pair=call.get('pair', ''), same_section_rows=len(same_place),
            other_arms=len(others), comparator_kind=kind, comparator=comp,
            copied_fields=';'.join(f for f in COPIED if f in call),
            k26_04_kind=k4[at]['comparator_kind'], k26_04_comparator=k4[at]['comparator'],
            agrees_with_k26_04=(kind, comp) == (k4[at]['comparator_kind'], k4[at]['comparator']),
            serial=at in serial_j, pair_side=at in sides, unresolved=' | '.join(unresolved)))

    # the union by exact position
    union = sorted(set(selected) | serial_j | sides)
    urows = []
    for q in union:
        h = pos[q]['digest']
        urows.append(dict(position=q, log=pos[q]['log'], digest=h, original=archive[h]['id'] if h in archive else '',
                          population='checked' if h in archive else 'outside the 312', selected=q in selected,
                          serial=q in serial_j, pair_side=q in sides, i26_04_side=q in i4))
    kinds = Counter(c['comparator_kind'] for c in calls)
    ledger = {r['denominator']: r for r in table('b27-03-ledger/ledger.csv')}
    pop = Counter(r['population'] for r in urows)
    s, se, sd = set(selected), serial_j, sides
    summary = dict(
        task='D27-05', pins=pins, history_blobs_sha256=blobs, history_commits=LOGS,
        positions_resolved=len(raw), arm_mismatches_with_i26_01=arm_mismatch,
        comparisons=dict(total=len(calls), kinds=dict(sorted(kinds.items())),
                         split_by_kind={k: dict(Counter(c['verdict'] for c in calls if c['comparator_kind'] == k))
                                        for k in sorted(kinds)},
                         agree_with_k26_04=sum(c['agrees_with_k26_04'] for c in calls),
                         ledger_row=dict(total=ledger['comparisons of the selected calls']['total'],
                                         detail=ledger['comparisons of the selected calls']['detail']),
                         paired_calls=sorted(c['id'] for c in calls if c['comparator_kind'] == 'paired'),
                         unpaired_calls=sorted(c['id'] for c in calls if c['comparator_kind'] == 'unpaired'),
                         copied_calls=sorted(c['id'] for c in calls if c['comparator_kind'] == 'copied')),
        serial=dict(j26_02=len(serial_j), l26_02=len(serial_l), equal=serial_j == serial_l,
                    within_selected=len(serial_j & s)),
        pairs=dict(groups_with_a_pair_index=len(groups), explicit=len(explicit), sides=len(sides),
                   equal_to_i26_04_rows=sides == i4, not_explicit=odd),
        union=dict(total=len(union), selected=len(s), serial=len(se), pair_sides=len(sd),
                   selected_and_serial=len(s & se), selected_and_pair_side=len(s & sd), serial_and_pair_side=len(se & sd),
                   all_three=len(s & se & sd),
                   selected_and_pair_side_calls=sorted(f"{selected[q]['id']} {q}" for q in s & sd),
                   by_population=dict(pop), ledger_row=dict(
                       total=ledger['selected, serial and paired positions, united by identity']['total'],
                       detail=ledger['selected, serial and paired positions, united by identity']['detail'])),
        unresolved=dict(Counter(u for c in calls for u in c['unresolved'].split(' | ') if u)),
    )
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (('calls.csv', calls), ('union.csv', urows)):
        b = io.StringIO()
        w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        (OUT / name).write_text(b.getvalue())
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('pins', 'history_blobs_sha256',
                                                                   'history_commits')}, indent=1))
    ok = (not arm_mismatch and summary['comparisons']['agree_with_k26_04'] == 215 and serial_j == serial_l
          and sides == i4 and len(union) == int(summary['union']['ledger_row']['total']))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
