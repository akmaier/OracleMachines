"""S24-03: the 67 R24-08 input-only originals at row level.
Inputs (read only): R24-08's reconcile.json (pinned) for the 67 originals and their invocations classed 'input digest';
R24-05's execution-record map (imported unchanged); each producing record at HEAD, with its result commit; I22-05's
index (pinned) for each reference's source and call.
  locate     per invocation: the producing row found from the call's own identity (D17-01 / R19-02: id, pair, arm;
             K20-13: tag, arm; R19-01: round, arm; dec16-noon: neutral name, arm) and every position in the record that
             holds the source digest;
  classes    the producing row holds the full input digest (field named) / the digest is elsewhere in the producing
             record only (file header or another row) / the digest is only in a different execution's record (the
             'identifier inside a different trial') / ambiguous (several candidate rows) / not found;
  control    on a copy of D17-01's log, two rows of different inputs exchange their sha256 field: the set of digests
             in the file is unchanged, so a file-wide test passes both calls; the row-level test rejects both.
No producer, solver or checker is run.
Output: experiments/results/s24-03-input-rows/input_rows.json
Run from the repository root: python3 -m experiments.claude_s24_03_input_rows
Written by Opus (Claude Opus 5.5) for todo.md task S24-03.
"""
from collections import Counter, defaultdict
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from experiments.claude_r24_05_witness_logs import EIGHT, PRODUCER, digests

R = Path('experiments/results')
OUT = Path('experiments/results/s24-03-input-rows')
PINS = {'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        'i22-05-aggregate-index/index.json': '62615a6394e2df4879540297e8781f6759fc8d55d43e7bf2ed48759efd0a1bba'}
RECORD = {**EIGHT, **PRODUCER}
# runs whose I22-05 references point at a record another execution wrote (R24-05: scratch copies of dec16-noon files)
FOREIGN = {'d1711': 'cnf-opus-dec16-noon', 'g22-11-aj5-replication': 'cnf-opus-dec16-noon'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def load(p):
    b = (R / p).read_bytes()
    return [json.loads(x) for x in b.splitlines() if x.strip()] if p.endswith('.jsonl') else json.loads(b)


def paths(o, digest, at='$'):
    """every JSON path whose string value is (or contains) the digest"""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from paths(v, digest, f'{at}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from paths(v, digest, f'{at}[{i}]')
    elif isinstance(o, str) and digest in o:
        yield at


def rows_of(rec, p):
    """(position, row) for the record's call-bearing rows"""
    if p.endswith('.jsonl'):
        return [(f'line {i + 1} $', r) for i, r in enumerate(rec)]
    if 'rows' in rec:
        return [(f'$.rows[{i}]', r) for i, r in enumerate(rec['rows'])]
    raise ValueError(p)


def candidates(run, call, rows):
    """rows matching the call's own identity, and the sub-path of the call inside the row"""
    if run in ('D17-01', 'R19-02'):
        i, pair, arm = re.fullmatch(r'(\d{5})_p(\d)_(\w+)', call).groups()
        return [(at, r, '') for at, r in rows if (r['id'], r['pair'], r['arm']) == (i, int(pair), arm)]
    if run == 'K20-13':
        tag, arm = call.rsplit('__', 1)
        return [(at, r, f'.{arm}') for at, r in rows if r['tag'] == tag and arm in r]
    if run == 'R19-01':
        _, arm, rnd = call.split('__')
        return [(at, r, '') for at, r in rows if (r['round'], r['arm']) == (int(rnd), arm)]
    if run == 'cnf-opus-dec16-noon':
        neutral, rest = call.split('__', 1)
        arm = rest.split('.')[0]
        return [(at, r, f'.{arm}') for at, r in rows if r['neutral'] == neutral and arm in r]
    raise ValueError(run)


def locate(run, call, src, rec, p):
    rows = rows_of(rec, p)
    where = list(paths(rec, src))
    in_rows = sorted({at for at, r in rows if any(True for _ in paths(r, src))})
    header = [w for w in where if not w.startswith(('$.rows[', '$['))] if not p.endswith('.jsonl') else []
    if run in FOREIGN:
        own = [at for at, r in rows if r.get('sha256') == src]
        return dict(cls='only in a different execution\'s record', producing_row=None, candidates=0,
                    field=None, digest_positions=own, header_fields=header,
                    note=f'{run} has no record of its own; the reference resolves to {FOREIGN[run]}\'s row')
    cand = candidates(run, call, rows)
    base = dict(candidates=len(cand), digest_positions=in_rows, header_fields=header)
    if len(cand) != 1:
        return dict(base, cls='ambiguous' if cand else 'not found', producing_row=[c[0] for c in cand], field=None)
    at, row, sub = cand[0]
    fields = [f'{at}{q[1:]}' for q in paths(row, src)]
    if fields:
        inside = [f for f in fields if sub and f.startswith(f'{at}{sub}')]
        return dict(base, cls='producing row', producing_row=at, call_path=f'{at}{sub}' if sub else at,
                    field=fields, field_inside_call_entry=bool(inside) or not sub)
    cls = ('elsewhere in the producing record: file header' if header else
           'elsewhere in the producing record: another row' if in_rows else 'not found')
    return dict(base, cls=cls, producing_row=at, field=None)


def row_test(rec, p, run, call, src):
    cand = candidates(run, call, rows_of(rec, p))
    return len(cand) == 1 and cand[0][1].get('sha256') == src


def main():
    r8 = pinned('r24-08-portable-reconcile/reconcile.json')
    ix = pinned('i22-05-aggregate-index/index.json')
    inp = {s for s, v in r8['originals'].items() if v['identified'] == 'input digest'}
    assert len(inp) == 67
    invs = [i for i in r8['invocations'] if i['source'] in inp and i['identified'] == 'input digest']
    others = Counter(i['identified'] for i in r8['invocations'] if i['source'] in inp and i['identified'] != 'input digest')
    refs = {(x['run'], x['call']): r['source'] for r in ix['rows'] for x in r['refs']}
    locators = {(x['run'], x['call']): x['ref'] for r in ix['rows'] for x in r['refs']}
    recs, commits = {}, {}
    out_rows = []
    for i in sorted(invs, key=lambda i: (i['run'], i['call'])):
        run, call, src = i['run'], i['call'], i['source']
        assert refs[(run, call)] == src
        p = RECORD[run]
        if p not in recs:
            recs[p] = load(p)
            commits[p] = git('log', '-1', '--format=%h %cI', '--', str(R / p)).strip()
        file_wide = src in set(digests(recs[p]))
        loc = locate(run, call, src, recs[p], p)
        if run == 'cnf-opus-dec16-noon':
            # the neutral name in the call resolves to the same id as I22-05's own locator
            row = dict(rows_of(recs[p], p))[loc['producing_row']]
            assert re.search(r'[#&]id=([^&]+)', locators[(run, call)]).group(1) == row['id'], call
        out_rows.append(dict(run=run, call=call, source=src, record=f'{R}/{p}', record_commit=commits[p],
                             file_wide=file_wide, **loc))
    assert all(r['file_wide'] for r in out_rows if r['run'] not in FOREIGN)

    # per original: the best class over its input-only invocations
    rank = ('producing row', 'elsewhere in the producing record: file header',
            'elsewhere in the producing record: another row', 'ambiguous',
            'only in a different execution\'s record', 'not found')
    per = defaultdict(list)
    for r in out_rows:
        per[r['source']].append(r)
    originals = {s: dict(best=min((r['cls'] for r in rs), key=rank.index), invocations=len(rs),
                         runs=sorted({r['run'] for r in rs}), verdict=r8['originals'][s]['verdict'])
                 for s, rs in sorted(per.items())}
    assert set(originals) == inp

    # control: exchange the sha256 field of two D17-01 rows of different inputs
    p = RECORD['D17-01']
    rec = copy.deepcopy(recs[p])
    a = next(k for k, r in enumerate(rec) if (r['id'], r['pair'], r['arm']) == ('02807', 0, 'v7k25'))
    b = next(k for k, r in enumerate(rec) if (r['id'], r['pair'], r['arm']) == ('02903', 0, 'v7k25'))
    rec[a]['sha256'], rec[b]['sha256'] = rec[b]['sha256'], rec[a]['sha256']
    calls = {c: refs[('D17-01', c)] for c in ('02807_p0_v7k25', '02903_p0_v7k25')}
    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, (R / 'x251-php-table/w6/run.jsonl').read_text().splitlines())}
    control = dict(
        copy=f'{R}/{p} with $.sha256 exchanged between line {a + 1} (02807 p0 v7k25) and line {b + 1} (02903 p0 v7k25)',
        file_digest_set_unchanged=set(digests(rec)) == set(digests(recs[p])),
        file_wide_test={c: s in set(digests(rec)) for c, s in calls.items()},
        row_test_original={c: row_test(recs[p], p, 'D17-01', c, s) for c, s in calls.items()},
        row_test_copy={c: row_test(rec, p, 'D17-01', c, s) for c, s in calls.items()},
        row_id_matches_w6_copy={c: rec[k]['sha256'] == w6[rec[k]['id']] for c, k in zip(calls, (a, b))})
    assert control['file_digest_set_unchanged'] and all(control['file_wide_test'].values())
    assert all(control['row_test_original'].values()) and not any(control['row_test_copy'].values())
    assert not any(control['row_id_matches_w6_copy'].values())

    summary = dict(
        originals=len(originals), invocations=len(out_rows),
        other_invocations_of_these_originals=dict(others),
        invocations_by_class=dict(Counter(r['cls'] for r in out_rows)),
        invocations_by_run_and_class={f"{k[0]}: {k[1]}": v for k, v in sorted(Counter((r['run'], r['cls']) for r in out_rows).items())},
        originals_by_best_class={k: dict(n=sum(v['best'] == k for v in originals.values()),
                                         SAT=sum(v['best'] == k and v['verdict'] == 'SAT' for v in originals.values()),
                                         UNSAT=sum(v['best'] == k and v['verdict'] == 'UNSAT' for v in originals.values()))
                                 for k in rank if any(v['best'] == k for v in originals.values())},
        producing_row_field_inside_call_entry=dict(Counter(r.get('field_inside_call_entry') for r in out_rows
                                                           if r['cls'] == 'producing row')),
        records={p: commits[p] for p in sorted(commits)})
    out = dict(summary=summary, control=control, originals=originals, invocations=out_rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'input_rows.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(summary=summary, control=control), indent=1))


if __name__ == '__main__':
    main()
