"""F25-04: do the receipt links of the E25-05 timing companion lead to the advertised calls?
Every link in the 215 companion rows is resolved directly in its pinned file, with no index or lookup table:
  receipt          `receipt_file` + `receipt_path` ($.records['<source>'] in the Dec 23 noon replay.json);
  match position   `match_position` (`<log> line N $` in a JSONL log, `<log> $.<rows>[i]` in a JSON log);
  verified record  `match_verified_record` (`cnf-opus-dec23-evening-review/audit.json $.verified[i]`).
At each target the run, tag (call), input digest and verdict are read and compared with the companion's cells, with
the manifest's selected set (C25-07) and with each other. A companion cell that differs from its own link's target but
equals another source (the match side, the manifest or another row) is flagged as filled from that source.
The log row's tag is rebuilt from its own fields as the producers wrote it (`<id>_<run>`, `<id>_p<pair>_<arm>`,
`<id>__<arm>` or `<id>`), its verdict from its in-run replay (`model:ok` SAT, `cert:ok` UNSAT), its input from the
manifest id and, where logged, from its own digest (F25-01's fields).
Controls run on a disposable copy of the companion: crossed links for 02582 and 02830, out-of-range indexes (a
verified record past the end, a log line past the end) and a repeated tag from a different run (the same call tag and
input, retained for D17-02 and S19-02).
E25-05's files are pinned and not rewritten. No producer, solver or checker is run.
Outputs: experiments/results/f25-04-receipt-links/{receipt_links.csv, receipt_links.json}
Run from the repository root: python3 -m experiments.claude_f25_04_receipt_links
Written by Opus (Claude Opus 5.5) for todo.md task F25-04.
"""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

R = Path('experiments/results')
OUT = R / 'f25-04-receipt-links'
PINS = {'e25-05-timing-companion/timing_companion.csv':
            '00b463cd4ba026a816e16a610001266a1076937b6ce72be66f6c7eae0f227e58',
        'e25-05-timing-companion/companion.json': 'a3ae9f58f044a3690b4427cbf0380ab5342138980d31a29aa365108e57a74e32',
        'cnf-opus-dec23-noon-review/replay.json': '9bf9c56cde0ee556bb7c96faebd497a7224dc5cfebdc3f8b8d174bc8b0165b10',
        'cnf-opus-dec23-evening-review/audit.json': 'a39a3f249e68797b4d64ac6bce8d94ec4bf9769b26619a746e10b2b9e2ae87c2',
        'c25-07-portable-manifest/manifest.json': '7675497a234aa9bc3fc7f4daa0e4590a9434314885326b27f53bffd3bc08fd3a',
        'f25-01-digest-columns/digest_columns.csv': '16b9fd0244442c2d73058acaa06f419838253bc359e434c1226c536ac645a07c',
        'cnf-opus-dec25-evening-review/audit.json': '3edb6e4956ad2566d3043301f5765d11e04e85c2fb2b2c220744adb468cf1cd2',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44'}
RUNS = {'d17-01-ag1-repeats': 'D17-01', 'd17-02-budget': 'D17-02', 'k20-20-exit-records': 'K20-20',
        'k20-21-r1908-fresh': 'K20-21', 'k20-22-replay-cpu': 'K20-22', 'r19-02-low-load': 'R19-02',
        's19-02-quiet': 'S19-02', 't19-15-23': 'T19-23'}


class LinkError(Exception):
    pass


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def resolve_json(obj, path):
    """Follow a `$.a.b[3]['key']` path; raise LinkError when a step is missing or out of range."""
    if not path.startswith('$'):
        raise LinkError(f'path {path!r} does not start at $')
    steps = re.findall(r"\.([A-Za-z0-9_\-]+)|\[(\d+)\]|\['([^']*)'\]", path[1:])
    if ''.join(f'.{a}' if a else f'[{b}]' if b else f"['{c}']" for a, b, c in steps) != path[1:]:
        raise LinkError(f'path {path!r} not understood')
    x = obj
    for a, b, c in steps:
        if b:
            i = int(b)
            if not isinstance(x, list) or i >= len(x):
                raise LinkError(f'index [{i}] out of range ({len(x) if isinstance(x, list) else "not a list"}) in {path}')
            x = x[i]
        else:
            k = a or c
            if not isinstance(x, dict) or k not in x:
                raise LinkError(f'key {k!r} missing in {path}')
            x = x[k]
    return x


def resolve_position(loc, root=R):
    log, rest = loc.split(' ', 1)
    data = (root / log).read_bytes()
    m = re.fullmatch(r'line (\d+) \$', rest)
    if m:
        lines = data.splitlines()
        n = int(m.group(1))
        if not 1 <= n <= len(lines):
            raise LinkError(f'line {n} out of range ({len(lines)} lines) in {log}')
        return log, json.loads(lines[n - 1])
    return log, resolve_json(json.loads(data), rest)


def row_tag(r):
    ident = r.get('id', r.get('name'))
    if 'run' in r:
        return f"{ident}_{r['run']}"
    if 'pair' in r:
        return f"{ident}_p{r['pair']}_{r['arm']}"
    if 'arm' in r:
        return f"{ident}__{r['arm']}"
    return ident


def check_row(c, ctx):
    """Resolve the three links of one companion row; return the per-link reading and the list of problems."""
    man, verified_doc, cols = ctx['manifest'], ctx['verified'], ctx['cols']
    problems, flags = [], []
    m = man.get(c['source'])
    if m is None:
        problems.append('source not in the manifest')
        return {}, problems, flags
    sel = {a: b['sha256'] for a, b in m['set']['roles'].items()}
    out = {}
    # receipt
    try:
        if c['receipt_file'] != str(R / 'cnf-opus-dec23-noon-review/replay.json'):
            raise LinkError(f"receipt file {c['receipt_file']} is not the pinned noon replay")
        rec = resolve_json(ctx['replay'], c['receipt_path'])
        out['receipt'] = dict(run=rec['run'], call=rec['call'], cnf=rec['hashes']['cnf'], label=rec['label'],
                              same_set=rec['hashes'] == sel, timeout=rec['timeout'])
        for cell, val in (('receipt_run', rec['run']), ('receipt_call', rec['call'])):
            if c[cell] != val:
                problems.append(f'{cell} {c[cell]!r} is not the receipt\'s {val!r}')
        if rec['hashes']['cnf'] != c['source']:
            problems.append('receipt input is not the row\'s source')
        if rec['label'] != c['verdict']:
            problems.append('receipt label is not the row\'s verdict')
        if rec['hashes'] != sel:
            problems.append('receipt set is not the selected set')
        if rec['timeout']:
            problems.append('receipt records a timeout')
        mr = m['set']['receipt']
        if (mr['run'], mr['call'], mr['path']) != (rec['run'], rec['call'], c['receipt_path']):
            problems.append('manifest receipt differs from the linked receipt')
    except LinkError as e:
        problems.append(f'receipt: {e}')
    # match position
    try:
        log, r = resolve_position(c['match_position'], ctx['root'])
        run = RUNS[log.split('/')[0]]
        ident = r.get('id', r.get('name'))
        verdict = {'model:ok': 'SAT', 'cert:ok': 'UNSAT'}.get(r.get('replay'))
        logged = cols.get(c['match_position'], {})
        digests = {logged.get('top_input_sha256'), logged.get('nested_input_sha256')} - {'', None}
        out['position'] = dict(run=run, tag=row_tag(r), id=ident, verdict=verdict,
                               input_logged=sorted(digests)[0] if digests else '')
        if run != c['match_run']:
            problems.append(f"match_run {c['match_run']} is not the log's run {run}")
        if row_tag(r) != c['match_tag']:
            problems.append(f"match_tag {c['match_tag']} is not the row's tag {row_tag(r)}")
        if ident != m['id']:
            problems.append(f'position names original {ident}, not {m["id"]}')
        if verdict != c['verdict']:
            problems.append('position replay is not the row\'s verdict')
        if digests and digests != {c['source']}:
            problems.append('position logs another input digest')
        if r.get('result') != 'certified':
            problems.append('position is not a certified call')
    except LinkError as e:
        problems.append(f'position: {e}')
    # verified record
    try:
        f, path = c['match_verified_record'].split(' ', 1)
        if f != 'cnf-opus-dec23-evening-review/audit.json':
            raise LinkError(f'verified record file {f} is not pinned')
        v = resolve_json(verified_doc, path)
        out['verified'] = dict(run=v['run'], call=v['call'], cnf=v['hashes']['cnf'], label=v['label'],
                               same_set=v['hashes'] == sel)
        if (v['run'], v['call']) != (c['match_run'], c['match_tag']):
            problems.append(f"verified record is {v['run']}/{v['call']}, not {c['match_run']}/{c['match_tag']}")
        if v['hashes']['cnf'] != c['source'] or v['label'] != c['verdict']:
            problems.append('verified record input or label differs')
        if v['hashes'] != sel:
            problems.append('verified record set is not the selected set')
    except LinkError as e:
        problems.append(f'verified record: {e}')
    # provenance of the receipt cells: equal to the receipt, or filled from the match side?
    if 'receipt' in out and 'position' in out:
        for cell, rv, mv in (('receipt_run', out['receipt']['run'], out['position']['run']),
                             ('receipt_call', out['receipt']['call'], out['position']['tag'])):
            if c[cell] != rv and c[cell] == mv:
                flags.append(f'{cell} filled from the match position')
    if 'position' in out and 'receipt' in out:
        for cell, rv, mv in (('match_run', out['receipt']['run'], out['position']['run']),
                             ('match_tag', out['receipt']['call'], out['position']['tag'])):
            if c[cell] != mv and c[cell] == rv:
                flags.append(f'{cell} filled from the receipt')
    return out, problems, flags


def main():
    companion = list(csv.DictReader(io.StringIO(pinned('e25-05-timing-companion/timing_companion.csv').decode())))
    e25 = json.loads(pinned('e25-05-timing-companion/companion.json'))
    evening = json.loads(pinned('cnf-opus-dec25-evening-review/audit.json'))
    ctx = dict(replay=json.loads(pinned('cnf-opus-dec23-noon-review/replay.json')),
               verified=json.loads(pinned('cnf-opus-dec23-evening-review/audit.json')),
               manifest={m['source']: m for m in json.loads(pinned('c25-07-portable-manifest/manifest.json'))['manifest']},
               cols={r['position']: r for r in csv.DictReader(io.StringIO(
                   pinned('f25-01-digest-columns/digest_columns.csv').decode()))},
               root=R)
    history = json.loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']
    logs = sorted({c['match_position'].split(' ')[0] for c in companion})
    for log in logs:
        e, = [v for v in history if v['path'] == str(R / log)]
        assert (R / log).read_bytes() == subprocess.run(['git', 'show', f"{e['commit']}:{R / log}"],
                                                        capture_output=True, check=True).stdout
        assert sha256((R / log).read_bytes()).hexdigest() == evening['log_sha256'][log]
    assert len(companion) == 215 and len(ctx['replay']['records']) == 258

    out, flags = [], Counter()
    for c in companion:
        res, problems, fl = check_row(c, ctx)
        assert not problems, (c['id'], problems)
        for f in fl:
            flags[f] += 1
        rc, po = res['receipt'], res['position']
        same = (rc['run'], rc['call']) == (po['run'], po['tag'])
        out.append(dict(id=c['id'], source=c['source'], verdict=c['verdict'], receipt_path=c['receipt_path'],
                        receipt_run=rc['run'], receipt_call=rc['call'], receipt_label=rc['label'],
                        receipt_set='selected' if rc['same_set'] else 'other',
                        match_position=c['match_position'], position_run=po['run'], position_tag=po['tag'],
                        position_id=po['id'], position_verdict=po['verdict'],
                        position_input_logged=po['input_logged'] or 'not logged',
                        verified_record=c['match_verified_record'],
                        verified_run=res['verified']['run'], verified_call=res['verified']['call'],
                        receipt_vs_match='same call' if same else
                        'same tag, other run' if rc['call'] == po['tag'] else
                        'same run, other tag' if rc['run'] == po['run'] else 'other run and tag',
                        companion_cells='all equal to their own link', flags=''))
    assert not flags
    rel = Counter(r['receipt_vs_match'] for r in out)
    assert rel == {'same call': e25['best_match']['exact'], 'same tag, other run': 2}
    other = sorted(r['id'] for r in out if r['receipt_vs_match'] != 'same call')
    assert other == ['02582', '02830']
    assert Counter(r['position_input_logged'] != 'not logged' for r in out) == {False: 212, True: 3}

    # controls on a disposable copy of the companion
    def control(label, change, expect):
        tmp = Path(tempfile.mkdtemp(prefix='f25-04-'))
        try:
            p = tmp / 'timing_companion.csv'
            p.write_bytes(pinned('e25-05-timing-companion/timing_companion.csv'))
            rows = list(csv.DictReader(p.open()))
            change({r['id']: r for r in rows})
            buf = io.StringIO()
            w = csv.DictWriter(buf, list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
            p.write_text(buf.getvalue())
            rows = list(csv.DictReader(p.open()))
        finally:
            shutil.rmtree(tmp)
        rejected, flagged = {}, {}
        for c in rows:
            _, problems, fl = check_row(c, ctx)
            if problems:
                rejected[c['id']] = problems
            if fl:
                flagged[c['id']] = fl
        assert sorted(rejected) == expect, (label, rejected)
        return dict(control=label, rejected=rejected, flagged=flagged)

    def crossed_receipts(rows):
        a, b = rows['02582'], rows['02830']
        a['receipt_path'], b['receipt_path'] = b['receipt_path'], a['receipt_path']

    def crossed_positions(rows):
        a, b = rows['02582'], rows['02830']
        for k in ('match_position', 'match_verified_record'):
            a[k], b[k] = b[k], a[k]

    def receipt_cells_from_match(rows):
        for k in ('02582', '02830'):
            rows[k]['receipt_run'] = rows[k]['match_run']

    nv = len(ctx['verified']['verified'])

    def verified_past_end(rows):
        rows['02582']['match_verified_record'] = f'cnf-opus-dec23-evening-review/audit.json $.verified[{nv}]'

    def line_past_end(rows):
        log = rows['02582']['match_position'].split(' ')[0]
        n = len((R / log).read_bytes().splitlines())
        rows['02582']['match_position'] = f'{log} line {n + 1} $'

    v = ctx['verified']['verified']
    twin = None
    for c in companion:
        i = int(re.findall(r'\[(\d+)\]', c['match_verified_record'])[0])
        others = [j for j, x in enumerate(v) if j != i and x['call'] == v[i]['call']
                  and x['hashes']['cnf'] == v[i]['hashes']['cnf'] and x['run'] != v[i]['run']]
        if others:
            twin = (c['id'], others[0], v[others[0]]['run'], v[i]['run'], v[i]['call'])
            break
    assert twin

    def repeated_tag(rows):
        rows[twin[0]]['match_verified_record'] = f'cnf-opus-dec23-evening-review/audit.json $.verified[{twin[1]}]'

    def repeated_tag_run(rows):
        rows[twin[0]]['match_run'] = twin[2]

    controls = [control('crossed receipt links 02582 / 02830', crossed_receipts, ['02582', '02830']),
                control('crossed match positions and verified records 02582 / 02830', crossed_positions,
                        ['02582', '02830']),
                control('receipt run filled from the match run (02582, 02830)', receipt_cells_from_match,
                        ['02582', '02830']),
                control(f'verified record index past the end ($.verified[{nv}])', verified_past_end, ['02582']),
                control('log line past the end', line_past_end, ['02582']),
                control(f'repeated tag {twin[4]} from a different run: verified record of {twin[2]} instead of '
                        f'{twin[3]}', repeated_tag, [twin[0]]),
                control(f'repeated tag {twin[4]}: match_run changed to {twin[2]}', repeated_tag_run, [twin[0]])]
    assert controls[2]['flagged'] == {k: ['receipt_run filled from the match position'] for k in ('02582', '02830')}
    assert any('out of range' in e for e in controls[3]['rejected']['02582'])
    assert any('out of range' in e for e in controls[4]['rejected']['02582'])

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'receipt_links.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(out)
    result = dict(task='F25-04', inputs=PINS, rows=len(out), links_resolved=3 * len(out),
                  receipt_vs_match=dict(rel),
                  receipt_differs_from_match={r['id']: dict(receipt=f"{r['receipt_run']} {r['receipt_call']}",
                                                            match=f"{r['position_run']} {r['position_tag']}",
                                                            position=r['match_position']) for r in out
                                              if r['receipt_vs_match'] != 'same call'},
                  receipt_set=dict(Counter(r['receipt_set'] for r in out)),
                  input_logged_at_position=sum(r['position_input_logged'] != 'not logged' for r in out),
                  cells_filled_from_another_source=dict(flags), controls=controls)
    (OUT / 'receipt_links.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: result[k] for k in ('rows', 'receipt_vs_match', 'receipt_differs_from_match',
                                             'cells_filled_from_another_source')}, indent=1))


if __name__ == '__main__':
    main()
