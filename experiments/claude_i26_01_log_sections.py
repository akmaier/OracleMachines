"""I26-01: account for every section of every timing log.
Reads the eight timing logs at their history-pinned blobs (D25-02's history references), finds every row list in each
file (a list holding objects, or any list under a `rows` key) and requires the set of row lists to equal the declared
sections, with their row counts. Every row is classified from its printed fields (Decimal; clock = worker_cpu if
present, else cpu; certified rows add checker_cpu; unfinished rows must print 10.0 and no checker cost), and its input
digest is derived from one stated source:
  row sha256          the row prints the full input digest (also compared with the id route where both exist);
  id -> U24-08        the row's `id` (or `name`) is a checked original's id in the U24-08 archive table;
  section header      the section's `source_sha256` header (K20-22 r1901), which must equal the pinned header digest;
  AS9 manifest        T19-15 rows by position: row i belongs to manifest entry i // 6, whose n, k, kind and truth must
                      equal the row's (the row prints no digest).
The resulting positions must equal Q24-08's 480 positions with the same digest and class. Every unaccounted row,
missing or unknown section, duplicated position (in a log or in the census) or wrong header digest is reported by
position and makes the check fail (exit 1). Controls run the same check on in-memory copies with one change each.
Outputs: experiments/results/i26-01-log-sections/{sections.csv, positions.csv, census.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_i26_01_log_sections
Written by Opus (Claude Opus 5.5) for todo.md task I26-01.
"""
from collections import Counter
import copy
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
OUT = R / 'i26-01-log-sections'
PINS = {'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'd25-02-recovery-export/recovery_export.json':
            '2dd9117769c0ff8985ebcb04762ea13eaf67dbdd35b30098c6db64cbf27ffb44',
        'h26-04-union-by-log/logs.csv': '8c188a7384bd6d566223ed00e89b43e47eb15b609d9c4472c65b22f9656900e2'}
LOGS = {'d17-01-ag1-repeats/runs.jsonl': '42d2751c4419876010ba40c6bfbf8142dc4025fea95602863caed3e7966f09d2',
        'd17-02-budget/runs.jsonl': '57bbeaed7305eabb8d6e7814de7266786ce2ef36dd76d63864f97438e501dd56',
        'k20-20-exit-records/runs.jsonl': 'faa7061c294faf2be44b0666a7696a66b6130a68eed3b07541f8088290f98687',
        'k20-21-r1908-fresh/run.json': '5a4ac9ade41794d742c28f87772a42c0c551384fbf742e0e5f0ee2aa67d5cf00',
        'k20-22-replay-cpu/run.json': '1f15d813ab2eaa727188e4b7a28c6360fe31659811fd903afad96730d4d7d886',
        'r19-02-low-load/runs.jsonl': 'c6d908f0743ae612a2f4445cfdf13b6452f545690b4c5f7efdc5d5a33c0c00e6',
        's19-02-quiet/runs.jsonl': 'c4bfa1fbcc5cd4e70f3b282c82844ed69a2568b0c6d1b0dadc78a814a42a77a4',
        't19-15-23/run.json': '6a97a3495d28ae87c3abb1f34d5bd0e2815d42a4133520d79f76044041896518'}
# Declared row lists per log: section path -> rows. None is a JSONL file (one row per line).
SECTIONS = {'d17-01-ag1-repeats/runs.jsonl': {None: 32}, 'd17-02-budget/runs.jsonl': {None: 38},
            'k20-20-exit-records/runs.jsonl': {None: 38}, 'k20-21-r1908-fresh/run.json': {'rows': 12},
            'k20-22-replay-cpu/run.json': {'y2018.rows': 200, 'r1901.rows': 9},
            'r19-02-low-load/runs.jsonl': {None: 16}, 's19-02-quiet/runs.jsonl': {None: 38},
            't19-15-23/run.json': {'T19-15': 72, 'T19-23': 25}}
HEADERS = {('k20-22-replay-cpu/run.json', 'r1901.rows'):
           'd9748eb30378b8ebb61a912262b3252acc641022257e3841afd38cf01fd62380'}
AS9 = ('t19-15-23/run.json', 'T19-15')
AS9_FIELDS = ('n', 'k', 'kind', 'truth')
TEN = Decimal(10)


class Strict(ValueError):
    pass


def strict(pairs):
    keys = [k for k, _ in pairs]
    if len(set(keys)) != len(keys):
        raise Strict('repeated key ' + ', '.join(sorted(k for k, n in Counter(keys).items() if n > 1)))
    return dict(pairs)


def loads(b):
    def const(x):
        raise Strict('non-finite number ' + x)
    return json.loads(b, object_pairs_hook=strict, parse_float=Decimal, parse_constant=const)


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def row_lists(obj, path=''):
    """Every list holding an object, or any list under a `rows` key, by dotted path."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from row_lists(v, f'{path}.{k}' if path else k)
    elif isinstance(obj, list):
        if path.split('.')[-1] == 'rows' or any(isinstance(x, (dict, list)) for x in obj):
            yield path, obj
        # objects inside a row list are rows; nested lists of objects inside rows are still reported
        for i, x in enumerate(obj):
            for p, v in row_lists(x, f'{path}[{i}]'):
                yield p, v


def classify(call):
    """(class, clock field, clock, checker) from the printed fields, or raise ValueError."""
    field = 'worker_cpu' if 'worker_cpu' in call else 'cpu'
    clock, checker, result = call.get(field), call.get('checker_cpu'), call.get('result')
    if not isinstance(clock, (Decimal, int)) or isinstance(clock, bool):
        raise ValueError(f'clock {field} is {clock!r}')
    if result == 'certified':
        if not isinstance(checker, (Decimal, int)) or isinstance(checker, bool):
            raise ValueError(f'certified row with checker_cpu {checker!r}')
        fits = clock + checker <= TEN
        if 'fits_10s' in call and call['fits_10s'] is not fits:
            raise ValueError(f'fits_10s {call["fits_10s"]} but {clock} + {checker} = {clock + checker}')
        return ('fit' if fits else 'over'), field, clock, checker
    if result in ('timeout', 'deadline'):
        if clock != TEN or checker is not None:
            raise ValueError(f'{result} row prints {field} {clock} and checker_cpu {checker!r}')
        return result, field, clock, None
    raise ValueError(f'result {result!r}')


def census(logs, reference, ids, manifest, headers=HEADERS, sections=SECTIONS):
    """Account for every row of every log. logs: {path: bytes}; reference: Q24-08 rows. Returns (positions, errors)."""
    errors, out = [], {}
    ref = {}
    for r in reference:
        if r['at'] in ref:
            errors.append(f"census: duplicated position {r['at']}")
        ref[r['at']] = r
    if set(logs) != set(sections):
        errors += [f'log missing: {p}' for p in sorted(set(sections) - set(logs))]
        errors += [f'log not declared: {p}' for p in sorted(set(logs) - set(sections))]
    for log in sorted(set(logs) & set(sections)):
        b, declared = logs[log], sections[log]
        try:
            if log.endswith('.jsonl'):
                found = {None: [loads(x) for x in b.splitlines()]}
                obj = None
            else:
                obj = loads(b)
                found = dict(row_lists(obj))
        except (ValueError, Strict) as e:
            errors.append(f'{log}: not strict JSON ({e})')
            continue
        for s in sorted(set(declared) - set(found), key=str):
            errors.append(f'{log}: missing section {s}')
        for s in sorted(set(found) - set(declared), key=str):
            errors.append(f'{log}: unknown row list {s} ({len(found[s])} rows unaccounted)')
        for s in sorted(set(declared) & set(found), key=str):
            calls, name = found[s], s or '(lines)'
            if len(calls) != declared[s]:
                errors.append(f'{log}: section {name} has {len(calls)} rows, declared {declared[s]}')
            header = None
            if (log, s) in headers:
                parent = obj[s.split('.')[0]]
                header = parent.get('source_sha256')
                if header != headers[log, s]:
                    errors.append(f'{log}: section {name} header source_sha256 {header} != pinned {headers[log, s]}')
            for i, call in enumerate(calls):
                at = f'{log} line {i + 1} $' if s is None else f'{log} $.{s}[{i}]'
                if at in out:
                    errors.append(f'{at}: duplicated position')
                    continue
                if not isinstance(call, dict):
                    errors.append(f'{at}: row is {type(call).__name__}, not an object')
                    continue
                try:
                    cls, field, clock, checker = classify(call)
                except ValueError as e:
                    errors.append(f'{at}: unaccounted row ({e})')
                    continue
                key, alike = call.get('id', call.get('name')), ''
                if (log, s) in headers:
                    if key is not None or 'sha256' in call:
                        errors.append(f'{at}: row names its own input under a header digest')
                        continue
                    digest, source = header, f'section header {s.split(".")[0]}.source_sha256'
                elif (log, s) == AS9:
                    j = i // 6
                    if j >= len(manifest) or any(manifest[j][f] != call.get(f) for f in AS9_FIELDS):
                        errors.append(f'{at}: no AS9 manifest entry {j} with equal {", ".join(AS9_FIELDS)}')
                        continue
                    digest, source = manifest[j]['sha256'], f'AS9 manifest entry {j} by position'
                    alike = sum(all(m[f] == call.get(f) for f in AS9_FIELDS) for m in manifest)
                elif key in ids:
                    digest, source = ids[key], 'id -> U24-08 archive table'
                    if 'sha256' in call:
                        if call['sha256'] != digest:
                            errors.append(f'{at}: row sha256 {call["sha256"]} != {digest} for id {key}')
                            continue
                        source = 'row sha256 (= id -> U24-08 archive table)'
                else:
                    errors.append(f'{at}: unaccounted row (id {key!r} is not a checked original and no other '
                                  'digest source applies)')
                    continue
                out[at] = dict(position=at, log=log, section=s or '(lines)', index=i, digest=digest,
                               digest_source=source, as9_entries_with_equal_fields=alike, row_key=key or '', arm=call.get('arm') or '',
                               result=call['result'], clock_field=field, clock=str(clock),
                               checker_cpu='' if checker is None else str(checker),
                               clock_plus_checker='' if checker is None else str(clock + checker), cls=cls)
    for at in sorted(set(ref) - set(out)):
        errors.append(f'{at}: census position without an accounted row')
    for at in sorted(set(out) - set(ref)):
        errors.append(f'{at}: accounted row not in the census')
    for at in sorted(set(ref) & set(out)):
        if (out[at]['digest'], out[at]['cls']) != (ref[at]['digest'], ref[at]['cls']):
            errors.append(f"{at}: digest/class {out[at]['digest'][:16]}/{out[at]['cls']} != census "
                          f"{ref[at]['digest'][:16]}/{ref[at]['cls']}")
    return out, errors


def history(log):
    """The working file must equal its history-pinned blob, which must be the blob at the pinned commit."""
    refs = {r['path']: r for r in loads(pinned('d25-02-recovery-export/recovery_export.json'))['history_references']}
    ref = refs[str(R / log)]
    at_commit = subprocess.run(['git', 'rev-parse', f"{ref['commit']}:{R / log}"], capture_output=True, text=True,
                               check=True).stdout.strip()
    blob = subprocess.run(['git', 'cat-file', 'blob', ref['blob']], capture_output=True, check=True).stdout
    b = (R / log).read_bytes()
    assert at_commit == ref['blob'] and blob == b and sha256(b).hexdigest() == LOGS[log], log
    return b, dict(commit=ref['commit'], blob=ref['blob'], sha256=LOGS[log])


def controls(logs, reference, ids, manifest):
    def edit(log, f):
        c = dict(logs)
        o = loads(c[log])
        f(o)
        c[log] = json.dumps(o, default=float).encode()
        return c

    k22, t19 = 'k20-22-replay-cpu/run.json', 't19-15-23/run.json'

    def dup_line(log, i):
        c = dict(logs)
        lines = c[log].splitlines(keepends=True)
        c[log] = b''.join(lines[:i + 1] + [lines[i]] + lines[i + 1:])
        return c

    def drop(o, k):
        del o[k]

    def extra(o):
        o['r1902'] = copy.deepcopy(o['r1901'])

    def header(o):
        o['r1901']['source_sha256'] = ids['02774']

    def as9_shift(o):
        o['T19-15'].insert(0, o['T19-15'].pop())

    cases = [('positive: unchanged logs', logs, reference, 0),
             ('missing section: K20-22 r1901 removed', edit(k22, lambda o: drop(o, 'r1901')), reference, 1),
             ('missing section: T19-15 removed', edit(t19, lambda o: drop(o, 'T19-15')), reference, 1),
             ('unknown row list: K20-22 r1902 (a copy of r1901) added', edit(k22, extra), reference, 1),
             ('unknown row list: T19-23 nested under an extra key', edit(t19, lambda o: o.update(
                 extra=dict(rows=o['T19-23'][:1]))), reference, 1),
             ('duplicated position: S19-02 line 3 repeated', dup_line('s19-02-quiet/runs.jsonl', 2), reference, 1),
             ('duplicated position: K20-22 y2018 row 45 repeated', edit(k22, lambda o: o['y2018']['rows'].insert(
                 46, o['y2018']['rows'][45])), reference, 1),
             ('duplicated position: census lists one position twice', logs, reference + [reference[0]], 1),
             ('repeated JSON key: K20-22 r1901 written twice', {**logs, k22: logs[k22].replace(
                 b'"r1901":', b'"r1901": {}, "r1901":', 1)}, reference, 1),
             ('wrong section header digest: r1901 names 02774', edit(k22, header), reference, 1),
             ('AS9 position shift: last T19-15 row moved first', edit(t19, as9_shift), reference, 1),
             ('unaccounted row: unknown id in R19-02 line 1', {**logs, 'r19-02-low-load/runs.jsonl': logs[
                 'r19-02-low-load/runs.jsonl'].replace(b'"02401"', b'"99999"', 1)}, reference, 1)]
    res = []
    for name, l, ref, want in cases:
        out, errors = census(l, ref, ids, manifest)
        got = 1 if errors else 0
        assert got == want, (name, errors[:3])
        res.append(dict(case=name, exit=got, positions=len(out), errors=len(errors), first_errors=errors[:4]))
    return res


def main():
    reference = loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    archive = loads(pinned('u24-08-archive-table/archive_table.json'))['rows']
    manifest = loads(pinned('as9-futoshiki-large/manifest.json'))
    ids = {a['id']: a['source'] for a in archive}
    verdict = {a['source']: a['verdict'] for a in archive}
    assert len(ids) == len(archive) == 312
    logs, pins = {}, {}
    for log in LOGS:
        logs[log], pins[log] = history(log)
    out, errors = census(logs, reference, ids, manifest)
    if errors:
        print(f'FAILED: {len(errors)} unaccounted', file=sys.stderr)
        for e in errors:
            print('  ' + e, file=sys.stderr)
        sys.exit(1)
    assert len(out) == 480
    q24 = {r['at']: r for r in reference}
    as9_truth = {m['sha256']: 'SAT' if m['truth'] else 'UNSAT' for m in manifest}
    for at, r in out.items():
        r['in_312'] = r['digest'] in verdict
        r['label'] = verdict.get(r['digest']) or as9_truth[r['digest']] + ' (AS9 manifest label, not checked)'
        r['q24_08_via'] = q24[at]['via']

    h26 = {r['log']: int(r['rows']) for r in csv.DictReader(pinned('h26-04-union-by-log/logs.csv').decode()
                                                            .splitlines())}
    sections = []
    for log in LOGS:
        for s, n in SECTIONS[log].items():
            rs = [r for r in out.values() if r['log'] == log and r['section'] == (s or '(lines)')]
            c = Counter(r['cls'] for r in rs)
            sections.append(dict(log=log, section=s or '(lines)', rows=len(rs), fit=c['fit'], over=c['over'],
                                 timeout=c['timeout'], deadline=c['deadline'],
                                 inputs=len({r['digest'] for r in rs}),
                                 inputs_in_312=len({r['digest'] for r in rs if r['in_312']}),
                                 digest_sources=';'.join(f'{k}={v}' for k, v in
                                                         sorted(Counter(r['digest_source'].split(' entry')[0]
                                                                        for r in rs).items())),
                                 header_digest=HEADERS.get((log, s), ''), history_commit=pins[log]['commit'],
                                 history_blob=pins[log]['blob']))
    for log in LOGS:
        assert sum(s['rows'] for s in sections if s['log'] == log) == sum(SECTIONS[log].values())
    read = {log: n for log, n in h26.items()}
    not_read = [s for s in sections if s['section'] in ('r1901.rows', 'T19-15')]
    assert sum(read.values()) == 399 and sum(s['rows'] for s in not_read) == 81
    assert all(read[log] == sum(s['rows'] for s in sections if s['log'] == log and s not in not_read) for log in LOGS)

    digests = {r['digest'] for r in out.values()}
    in312 = {d for d in digests if d in verdict}
    totals = dict(
        positions=len(out), sections=len(sections), classes=dict(Counter(r['cls'] for r in out.values())),
        digest_sources=dict(Counter(r['digest_source'].split(' entry')[0] for r in out.values())),
        source_vs_q24_08=dict(Counter(f"{r['digest_source'].split(' entry')[0]} | {r['q24_08_via']}"
                                      for r in out.values())),
        inputs=len(digests), inputs_in_312=dict(total=len(in312), **Counter(verdict[d] for d in in312)),
        inputs_outside_312=len(digests - in312),
        rows_outside_312=dict(Counter(r['cls'] for r in out.values() if not r['in_312'])),
        h26_04_read=dict(rows=399, by_log=read),
        not_read_by_h26_04={f"{s['log']} {s['section']}": dict(rows=s['rows'], fit=s['fit'], over=s['over'],
                                                               timeout=s['timeout'], inputs=s['inputs'],
                                                               inputs_in_312=s['inputs_in_312'])
                            for s in not_read})
    assert totals['classes'] == dict(fit=342, over=17, timeout=92, deadline=29)
    assert totals['inputs'] == 232 and totals['inputs_in_312']['total'] == 220
    r1901 = [r for r in out.values() if r['section'] == 'r1901.rows']
    assert {r['digest'] for r in r1901} == {HEADERS['k20-22-replay-cpu/run.json', 'r1901.rows']}
    assert r1901[0]['in_312'] and all(r['cls'] == 'timeout' for r in r1901)
    assert not any(r['in_312'] for r in out.values() if r['section'] == 'T19-15')

    ctrl = controls(logs, reference, ids, manifest)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('sections.csv', sections), ('positions.csv', sorted(out.values(), key=lambda r: (
            r['log'], r['section'], r['index'])))):
        with (OUT / name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    (OUT / 'controls.json').write_text(json.dumps(dict(task='I26-01', controls=ctrl), indent=1) + '\n')
    files = {n: sha256((OUT / n).read_bytes()).hexdigest() for n in ('sections.csv', 'positions.csv', 'controls.json')}
    (OUT / 'census.json').write_text(json.dumps(dict(task='I26-01', inputs=PINS, logs=pins, declared_sections={
        log: {str(s): n for s, n in v.items()} for log, v in SECTIONS.items()}, header_pins={
        f'{log} {s}': h for (log, s), h in HEADERS.items()}, totals=totals, files=files), indent=1, sort_keys=True)
        + '\n')
    print(json.dumps(totals, indent=1))
    for c in ctrl:
        print(f"{c['exit']} {c['case']}: {c['errors']} errors; {c['first_errors'][:1]}")


if __name__ == '__main__':
    main()
