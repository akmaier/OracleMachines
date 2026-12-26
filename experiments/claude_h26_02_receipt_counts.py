"""H26-02: validate the replay receipts' counts exactly and reject invalid rows cleanly.
G26-02's link check (imported unchanged, sha256 pinned) compared the nested counters with ==, so a count of 1 written
as true or 1.0 passed, and a receipt whose id or verifier was a list or an object raised a TypeError while the
receipts were recounted. This module runs a strict structural pass on replay.json first:
  json     strict UTF-8; repeated keys rejected at every depth; NaN and Infinity rejected;
  top      an object with exactly checked, locations, locations_tsv, originals, receipts, results, verifiers; the three
           counts int (not bool or float), locations_tsv str, receipts a list, results and verifiers objects;
  counts   every value in results and verifiers an int (not bool, float, null, string, list or object), >= 0;
  receipt  every receipt an object with exactly evidence, id, line, result, verdict, verifier; line int, the rest str.
If any of these fails, every failure is printed and nothing is recounted: the counts and links are reported as not
checked, so an ill-typed row is never counted. Only a well-typed file goes on to G26-02's validate(): links, the
recount (now exact, since every count is an int) and the review's totals. Missing or extra keys in results or
verifiers are caught by that recount.
Command (read-only): python3 -B -m experiments.claude_h26_02_receipt_counts --check [DIR]
DIR holds replay.json and locations.tsv (default: the reviewed files). Prints OK or each error; exit 0, 1, or 3 for a
usage error. The build (no arguments) checks the reviewed files, retains the 212 links (equal to G26-02's links.tsv),
reruns every G26-02 control and the Dec 26 early review's examples, and tests ill-typed counts and receipt fields on
temporary copies, each through the command.
Outputs: experiments/results/h26-02-receipt-counts/controls.json
Written by Opus (Claude Opus 5.5) for todo.md task H26-02.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from experiments import claude_g26_02_replay_links as g2

R = Path('experiments/results')
OUT = R / 'h26-02-receipt-counts'
G26_02 = ('experiments/claude_g26_02_replay_links.py', 'a7f01fe3c66f63d74292fd2765ffff27708be274e9780750137959126918019a')
LINKS = ('g26-02-replay-links/links.tsv', '344feb38dc8030527b3c16b25fa7c377c50226776f081c1a2def191744b3affa')
G26_02_CONTROLS = ('g26-02-replay-links/controls.json',
                   'e16280de1b8a9516ba8f94dfee528e664bfbebcbe3654f551aa6ecb609c9b941')
REVIEW = ('cnf-opus-dec26-early-review/controls.py', 'ee78fc6049d699aba3128c3a25b3984ec2e8030c8a17edc047e041242ba4c457')
COUNTS = ('results', 'verifiers')


class Bad(Exception):
    pass


def name(x):
    return 'null' if x is None else type(x).__name__


def pairs_hook(pairs):
    keys = [k for k, _ in pairs]
    seen = set()
    for k in keys:
        if k in seen:
            raise Bad(f'replay.json: repeated key {k!r}')
        seen.add(k)
    return dict(pairs)


def no_constant(c):
    raise Bad(f'replay.json: {c} is not a JSON number')


def structure(b):
    """Strict pass over replay.json bytes; returns a list of errors (empty: well-typed)."""
    try:
        obj = json.loads(b.decode('utf-8'), object_pairs_hook=pairs_hook, parse_constant=no_constant)
    except Bad as e:
        return [str(e)]
    except (UnicodeDecodeError, ValueError) as e:
        return [f'replay.json: not strict UTF-8 JSON ({e})']
    if not isinstance(obj, dict):
        return [f'replay.json: {name(obj)}, expected an object']
    errors = []
    if set(obj) != set(g2.TOP):
        errors.append(f'replay.json: keys {sorted(obj)}, expected {sorted(g2.TOP)}')
    for k, t in g2.TOP.items():
        if k in obj and type(obj[k]) is not t:
            errors.append(f'replay.json $.{k}: {name(obj[k])} {obj[k]!r:.60}, expected {t.__name__}')
    for k in COUNTS:
        if type(obj.get(k)) is dict:
            for key, v in obj[k].items():
                if type(v) is not int:
                    errors.append(f'replay.json $.{k}[{key!r}]: {name(v)} {v!r:.60}, expected int')
                elif v < 0:
                    errors.append(f'replay.json $.{k}[{key!r}]: {v}, expected a count >= 0')
    if type(obj.get('receipts')) is list:
        for i, rc in enumerate(obj['receipts']):
            where = f'replay.json $.receipts[{i}]'
            if type(rc) is not dict:
                errors.append(f'{where}: {name(rc)}, expected an object')
                continue
            if set(rc) != set(g2.RECEIPT):
                errors.append(f'{where}: keys {sorted(rc)}, expected {sorted(g2.RECEIPT)}')
            for k, t in g2.RECEIPT.items():
                if k in rc and type(rc[k]) is not t:
                    errors.append(f'{where}.{k}: {name(rc[k])} {rc[k]!r:.60}, expected {t.__name__}')
    return errors


def validate(directory, src=None):
    """Returns (errors, joined links or None)."""
    try:
        b = (directory / 'replay.json').read_bytes()
    except OSError as e:
        return [f'replay.json: {e.strerror}'], None
    errors = structure(b)
    if errors:
        return errors + ['not checked: links and counts (replay.json is not well-typed, so no row is counted)'], None
    try:
        return g2.validate(directory, src)
    except Exception as e:  # reported, never silent
        return [f'checker error: {type(e).__name__}: {e}'], None


def check(argv):
    if len(argv) not in (1, 2) or argv[0] != '--check' or (len(argv) == 2 and argv[1] in ('', '--check')):
        print('usage: python3 -B -m experiments.claude_h26_02_receipt_counts --check [DIR]', file=sys.stderr)
        return 3
    if len(argv) == 2:
        d = Path(argv[1])
        if not d.is_dir():
            print(f'usage error: {argv[1]!r} is not a directory', file=sys.stderr)
            return 3
        errors, _ = validate(d)
    else:
        d = Path(tempfile.mkdtemp(prefix='h26-02-'))
        try:
            (d / 'replay.json').symlink_to((R / g2.REPLAY[0]).resolve())
            (d / 'locations.tsv').symlink_to((R / g2.LOCATIONS).resolve())
            errors, _ = validate(d)
        finally:
            shutil.rmtree(d)
    print('OK' if not errors else '\n'.join(errors))
    return 1 if errors else 0


# ---- build: retained links and controls on temporary copies -------------------------------------------------------

def pinned(p, h):
    b = Path(p).read_bytes()
    assert sha256(b).hexdigest() == h, p
    return b


def command(directory):
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_h26_02_receipt_counts', '--check',
                        str(directory)], capture_output=True, text=True)
    assert not p.stderr, p.stderr
    return dict(rc=p.returncode, output=p.stdout.strip().replace(str(directory), '<copy>').splitlines())


def build():
    pinned(*G26_02)
    pinned(R / REVIEW[0], REVIEW[1])
    replay_b, table_b = g2.pin(*g2.REPLAY), (R / g2.LOCATIONS).read_bytes()
    replay, table = json.loads(replay_b), table_b.decode()
    watched = {str(R / g2.REPLAY[0]): g2.REPLAY[1], str(R / g2.LOCATIONS): sha256(table_b).hexdigest()}
    src = g2.records()

    # 1. the reviewed files, and the 212 links
    tmp = Path(tempfile.mkdtemp(prefix='h26-02-'))
    try:
        (tmp / 'replay.json').write_bytes(replay_b)
        (tmp / 'locations.tsv').write_bytes(table_b)
        errors, joined = validate(tmp, src)
    finally:
        shutil.rmtree(tmp)
    assert not errors, errors
    keys = list(joined[0])
    links = '\t'.join(keys) + '\n' + ''.join('\t'.join(str(j[k]) for k in keys) + '\n' for j in joined)
    assert sha256(links.encode()).hexdigest() == LINKS[1] == sha256(pinned(R / LINKS[0], LINKS[1])).hexdigest()
    p = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_h26_02_receipt_counts', '--check'],
                       capture_output=True, text=True)
    on_reviewed = dict(rc=p.returncode, output=p.stdout.strip().splitlines(), stderr=p.stderr)
    assert on_reviewed == dict(rc=0, output=['OK'], stderr=''), on_reviewed

    def run(texts):
        r_text, t_text = texts
        d = Path(tempfile.mkdtemp(prefix='h26-02-'))
        try:
            (d / 'replay.json').write_bytes(r_text if isinstance(r_text, bytes) else r_text.encode())
            (d / 'locations.tsv').write_text(t_text)
            return command(d)
        finally:
            shutil.rmtree(d)

    # 2. every G26-02 control: the same output as G26-02 recorded
    old = json.loads(pinned(R / G26_02_CONTROLS[0], G26_02_CONTROLS[1]))['controls']
    assert [c['case'] for c in old] == g2.CONTROLS
    g26_02 = []
    for c in old:
        res = run(g2.control(c['case'], replay, table))
        assert res == dict(rc=c['rc'], output=c['output']), (c['case'], res)
        g26_02.append(dict(case=c['case'], rc=res['rc'], errors=len(res['output']) if res['rc'] else 0,
                           same_as_g26_02=True))

    # 3. ill-typed copies: the replay edited as text or as an object, the table unchanged
    def dump(obj):
        return json.dumps(obj, indent=2, sort_keys=True) + '\n'

    def edited(fn):
        obj = json.loads(replay_b)
        fn(obj)
        return dump(obj), table

    cases = []

    def case(group, label, texts, expect):
        res = run(texts)
        assert res['rc'] == expect, (label, res)
        recounted = [e for e in res['output'] if 'recounted' in e]
        if expect == 1 and group != 'well-typed':
            assert res['output'][-1].startswith('not checked: links and counts') and not recounted, (label, res)
        cases.append(dict(group=group, case=label, rc=res['rc'], output=res['output']))

    def text(old, new):
        t = dump(replay)
        assert t.count(old) == 1, old
        return t.replace(old, new), table

    def put(section, key, v):
        return lambda o: o[section].__setitem__(key, v)

    one = {'results': 'alternate SAT', 'verifiers': 'verifier/verify_certificate_v4.py'}
    assert all(replay[s][k] == 1 for s, k in one.items())
    for s, k in one.items():
        for label, v in [('true', True), ('1.0', 1.0), ('null', None), ('"1"', '1'), ('[1]', [1]),
                         ('{"n": 1}', {'n': 1})]:
            case('ill-typed count', f'{s}[{k!r}] = {label}', edited(put(s, k, v)), 1)
        case('ill-typed count', f'{s}[{k!r}] = -1', edited(put(s, k, -1)), 1)
        case('ill-typed count', f'{s}[{k!r}] = NaN', text(f'"{k}": 1', f'"{k}": NaN'), 1)
        case('ill-typed count', f'{s}[{k!r}] = 1e0', text(f'"{k}": 1', f'"{k}": 1e0'), 1)
        case('repeated key', f'{s}: {k!r} repeated (1 then 1)',
             text(f'"{k}": 1', f'"{k}": 1,\n    "{k}": 1'), 1)
        # well-typed but wrong maps: G26-02's exact recount catches them
        case('well-typed', f'{s}: {k!r} missing', edited(lambda o: o[s].pop(k)), 1)
        case('well-typed', f'{s}: extra key with 0', edited(put(s, 'extra', 0)), 1)
        case('well-typed', f'{s}: extra key with 1', edited(put(s, 'extra', 1)), 1)
        case('well-typed', f'{s}[{k!r}] = 2', edited(put(s, k, 2)), 1)
    for k in ('checked', 'originals', 'locations'):
        v = replay[k]
        for label, x in [(f'{v}.0', float(v)), ('true', True), ('null', None)]:
            case('ill-typed count', f'{k} = {label}', edited(lambda o, k=k, x=x: o.__setitem__(k, x)), 1)
    case('ill-typed count', 'locations_tsv = [digest]',
         edited(lambda o: o.__setitem__('locations_tsv', [o['locations_tsv']])), 1)
    case('missing key', 'top-level results missing', edited(lambda o: o.pop('results')), 1)
    case('extra key', 'top-level extra key', edited(lambda o: o.__setitem__('note', 'x')), 1)
    case('repeated key', 'top-level checked repeated',
         text('"checked": 212', '"checked": 212,\n  "checked": 212'), 1)
    # every receipt field as a list or an object holding the right value; the first and a later receipt
    for i in (0, 121):
        for f in sorted(g2.RECEIPT):
            for label, wrap in [('a list', lambda x: [x]), ('an object', lambda x: {'value': x})]:
                case('ill-typed receipt field', f'receipts[{i}].{f} as {label}',
                     edited(lambda o, i=i, f=f, wrap=wrap: o['receipts'][i].__setitem__(f, wrap(o['receipts'][i][f]))),
                     1)
    for f, x in [('line', 2.0), ('line', True), ('line', '2'), ('id', None), ('verifier', None), ('id', 3)]:
        case('ill-typed receipt field', f'receipts[0].{f} = {x!r}',
             edited(lambda o, f=f, x=x: o['receipts'][0].__setitem__(f, x)), 1)
    case('missing key', 'receipts[0] without verifier', edited(lambda o: o['receipts'][0].pop('verifier')), 1)
    case('extra key', 'receipts[0] with an extra key', edited(lambda o: o['receipts'][0].__setitem__('x', 1)), 1)
    case('repeated key', 'receipts[0] with id repeated',
         (dump(replay).replace('"id": "00003"', '"id": "00003",\n      "id": "00003"', 1), table), 1)
    case('ill-typed receipt', 'receipts[0] a list', edited(lambda o: o['receipts'].__setitem__(0, list(o['receipts'][0]))), 1)
    case('ill-typed receipt', 'receipts[0] null', edited(lambda o: o['receipts'].__setitem__(0, None)), 1)
    case('ill-typed receipt', 'receipts an object', edited(lambda o: o.__setitem__('receipts', {'0': o['receipts'][0]})), 1)
    case('ill-typed receipt', 'replay.json a list', (dump([replay]), table), 1)
    case('ill-typed receipt', 'replay.json not UTF-8', (dump(replay).encode().replace(b'"00003"', b'"0000\xff"', 1),
                                                          table), 1)

    # 4. the early review's examples (cnf-opus-dec26-early-review/controls.py), rerun through this check
    v4 = 'verifier/verify_certificate_v4.py'
    review = []
    for label, fn, expect in [
            ('unchanged', lambda o: None, 0),
            ('results count one as 1.0', put('results', 'alternate SAT', 1.0), 1),
            ('results count one as True', put('results', 'alternate SAT', True), 1),
            ('verifiers count one as 1.0', put('verifiers', v4, 1.0), 1),
            ('verifiers count one as True', put('verifiers', v4, True), 1),
            ('results count one as 2', put('results', 'alternate SAT', 2), 1),
            ('list for id', lambda o: o['receipts'][0].__setitem__('id', []), 1),
            ('list for verifier', lambda o: o['receipts'][0].__setitem__('verifier', []), 1),
            ('changed result', lambda o: o['receipts'][0].__setitem__('result', 'rejected'), 1)]:
        obj = json.loads(replay_b)
        fn(obj)
        d = Path(tempfile.mkdtemp(prefix='h26-02-'))
        try:  # the review wrote json.dumps(obj) next to the reviewed table
            (d / 'replay.json').write_text(json.dumps(obj))
            (d / 'locations.tsv').write_bytes(table_b)
            res = command(d)
        finally:
            shutil.rmtree(d)
        assert res['rc'] == expect, (label, res)
        review.append(dict(case=label, rc=res['rc'], output=res['output']))

    for p, h in watched.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h, p
    by = {}
    for c in cases:
        by[c['group']] = by.get(c['group'], 0) + 1
    out = dict(task='H26-02', command='python3 -B -m experiments.claude_h26_02_receipt_counts --check [DIR]',
               inputs=dict(g26_02_module=dict(zip(('path', 'sha256'), G26_02)),
                           links=dict(zip(('path', 'sha256'), LINKS)),
                           g26_02_controls=dict(zip(('path', 'sha256'), G26_02_CONTROLS)),
                           review_controls=dict(zip(('path', 'sha256'), REVIEW)), originals=watched),
               retained=dict(links=len(joined), originals=len({j['id'] for j in joined}), links_tsv=LINKS[1],
                             on_reviewed=on_reviewed),
               summary=dict(g26_02_controls=len(g26_02), review_examples=len(review), copies=len(cases),
                            copies_by_group=by, rejected=sum(c['rc'] == 1 for c in cases)),
               g26_02_controls=g26_02, review_examples=review, copies=cases, originals_unchanged=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'controls.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps(out['summary'], indent=1))
    for c in review + cases:
        print(c['rc'], c['case'], '|', ' | '.join(c['output'])[:200])


if __name__ == '__main__':
    if sys.argv[1:]:
        sys.exit(check(sys.argv[1:]))
    build()
