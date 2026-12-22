"""L22-08: structural fidelity of K22-10's report comparator, and a structural comparator beside it.
Reproduction: K22-10's compare() (imported, unchanged) walks scalar leaves only, so a container with no leaves leaves no
trace. On copies of the stored I22-03 and I22-11 results it calls equal: a key absent on one side and an empty list on
the other, an empty list against an empty object, and an absent key against an empty object.
Structural comparator (this file): both JSON trees are walked together.
  containers  the node types must agree (object, array, string, integer, float, boolean, null; a boolean is never an
              integer, 1 and 1.0 differ); an object's key set must agree (a key on one side only is 'missing key',
              whatever its value); an array's length must agree, and entries are compared position by position (the
              same entries in another order are reported as 'moved entries');
  leaves      K22-10's declared diagnostic fields keep K22-10's own field_verdict() (line normalisation, truncation
              caps, 'indeterminate' at a cut) unchanged; every other leaf is compared exactly, value and type;
  order       object key order is not compared (JSON objects are unordered); array order is.
  verdict     per difference: the path and kind; per result: different if any difference is not 'equal after
              normalisation' or 'indeterminate', indeterminate if only those and at least one indeterminate, else equal.
Tests: the reproduction cases, null against absent / empty string / 0 / false, moved array entries (two rows
swapped), changed booleans, 1 against true and 1.0, reordered object keys, a new empty object nested in a row, and all
16 of K22-10's test pairs (captured from its unchanged tests()), whose expected verdicts must hold.
Output: experiments/results/l22-08-structural-compare/structural.json.
Run from the repository root: python3 -m experiments.claude_l22_08_structural_compare
Written by Opus (Claude Opus 5.5) for todo.md task L22-08.
"""
import copy
import json
from pathlib import Path

import experiments.claude_k22_10_scoped_compare as K

R = Path('experiments/results')
OUT = R / 'l22-08-structural-compare'


def kind(x):
    return ('null' if x is None else 'boolean' if isinstance(x, bool) else 'integer' if isinstance(x, int) else 'float' if isinstance(x, float)
            else 'string' if isinstance(x, str) else 'array' if isinstance(x, list) else 'object')


def walk(result, a, b, path, out):
    ka, kb = kind(a), kind(b)
    if ka != kb:
        out.append(dict(path=list(path), kind='type', a=ka, b=kb, verdict='different'))
        return
    if ka == 'object':
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(dict(path=list(path + (k,)), kind='missing key', side='a' if k not in a else 'b',
                                value_kind=kind(b[k] if k not in a else a[k]), verdict='different'))
            else:
                walk(result, a[k], b[k], path + (k,), out)
        return
    if ka == 'array':
        if len(a) != len(b):
            out.append(dict(path=list(path), kind='array length', a=len(a), b=len(b), verdict='different'))
        elif a != b and sorted(map(json.dumps, a)) == sorted(map(json.dumps, b)):
            moved = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
            out.append(dict(path=list(path), kind='moved entries', positions=moved, verdict='different'))
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(result, x, y, path + (i,), out)
        return
    spec = K.diag_spec(result, path) if ka == 'string' else None
    if spec:
        v, changed = K.field_verdict(a, b, *spec)
        if v != 'equal':
            out.append(dict(path=list(path), kind='diagnostic', truncation=spec[0], verdict=v, a=a, b=b, changed_lines=changed))
    elif a != b:
        out.append(dict(path=list(path), kind='leaf', a=a, b=b, verdict='different'))


def compare(result, raw_a, raw_b):
    out = []
    walk(result, json.loads(raw_a), json.loads(raw_b), (), out)
    vs = {d['verdict'] for d in out}
    overall = 'different' if 'different' in vs else 'indeterminate' if 'indeterminate' in vs else 'equal'
    return dict(verdict=overall, differences=out)


def captured_k22_10_pairs(s03, s11):
    pairs, orig = [], K.compare

    def cap(result, a, b):
        pairs.append((result, a, b))
        return orig(result, a, b)
    K.compare = cap
    try:
        ts = K.tests(s03, s11)
    finally:
        K.compare = orig
    assert len(ts) == len(pairs) == 16
    return [(t, p) for t, p in zip(ts, pairs)]


def main():
    s03 = (R / 'i22-03-rup-portable/portable.json').read_bytes()
    s11 = (R / 'i22-11-dependency-omission/omission.json').read_bytes()
    o = {'I22-03': json.loads(s03), 'I22-11': json.loads(s11)}
    tests = []

    def case(name, result, a, b, expect):
        ra, rb = json.dumps(a, indent=1), json.dumps(b, indent=1)
        k = K.compare(result, ra, rb)['verdict']
        s = compare(result, ra, rb)
        tests.append(dict(test=name, result=result, k22_10=k, structural=s['verdict'], expected=expect, as_expected=s['verdict'] == expect,
                          differences=[{x: d[x] for x in d if x not in ('a', 'b', 'changed_lines') or d['kind'] in ('type', 'leaf', 'array length')} for d in s['differences']][:4]))

    for result in ('I22-03', 'I22-11'):
        base = o[result]
        cp = copy.deepcopy
        a, b = cp(base), cp(base)
        b['added'] = []
        case(f'{result}: key absent vs empty array', result, a, b, 'different')
        a, b = cp(base), cp(base)
        a['added'], b['added'] = [], {}
        case(f'{result}: empty array vs empty object', result, a, b, 'different')
        a, b = cp(base), cp(base)
        b['added'] = {}
        case(f'{result}: key absent vs empty object', result, a, b, 'different')
        a, b = cp(base), cp(base)
        b['added'] = None
        case(f'{result}: key absent vs null', result, a, b, 'different')
        for other, label in (('', 'empty string'), (0, '0'), (False, 'false')):
            a, b = cp(base), cp(base)
            a['added'], b['added'] = None, other
            case(f'{result}: null vs {label}', result, a, b, 'different')
        rows = 'faults' if result == 'I22-03' else 'rows'
        a, b = cp(base), cp(base)
        b[rows][0], b[rows][1] = b[rows][1], b[rows][0]
        case(f'{result}: two {rows} entries swapped (moved entries)', result, a, b, 'different')
        a, b = cp(base), cp(base)
        b[rows][0]['added'] = {}
        case(f'{result}: empty object added inside {rows}[0]', result, a, b, 'different')
        a, b = cp(base), cp(base)
        b[rows] = list(reversed(b[rows]))
        b[rows] = list(reversed(b[rows]))
        b['summary'] = dict(reversed(list(b['summary'].items())))
        case(f'{result}: summary keys reordered', result, a, b, 'equal')
    a, b = copy.deepcopy(o['I22-11']), copy.deepcopy(o['I22-11'])
    i = next(i for i, r in enumerate(a['rows']) if isinstance(r.get('labels_bound'), bool))
    b['rows'][i]['labels_bound'] = not a['rows'][i]['labels_bound']
    case(f'I22-11: boolean flipped (rows[{i}].labels_bound, a stored boolean)', 'I22-11', a, b, 'different')
    a, b = copy.deepcopy(o['I22-03']), copy.deepcopy(o['I22-03'])
    b['baseline']['classifier']['rows'][0]['bare_empty_rejected'] = not a['baseline']['classifier']['rows'][0]['bare_empty_rejected']
    case('I22-03: boolean flipped (baseline.classifier.rows[0].bare_empty_rejected)', 'I22-03', a, b, 'different')
    a, b = copy.deepcopy(o['I22-11']), copy.deepcopy(o['I22-11'])
    a['added'], b['added'] = 1, True
    case('I22-11: 1 vs true', 'I22-11', a, b, 'different')
    a, b = copy.deepcopy(o['I22-11']), copy.deepcopy(o['I22-11'])
    a['added'], b['added'] = 1, 1.0
    case('I22-11: 1 vs 1.0', 'I22-11', a, b, 'different')
    case('I22-03: stored result against itself', 'I22-03', o['I22-03'], o['I22-03'], 'equal')
    case('I22-11: stored result against itself', 'I22-11', o['I22-11'], o['I22-11'], 'equal')
    earlier = []
    for t, (result, ra, rb) in captured_k22_10_pairs(s03, s11):
        s = compare(result, ra, rb)
        earlier.append(dict(test=t['test'], result=result, expected=t['expected'], k22_10=t['verdict'], structural=s['verdict'],
                            as_expected=s['verdict'] == t['expected'],
                            indeterminate_fields=[d['path'] for d in s['differences'] if d['verdict'] == 'indeterminate']))
    assert all(t['as_expected'] for t in tests), [t for t in tests if not t['as_expected']]
    assert all(t['as_expected'] for t in earlier), [t for t in earlier if not t['as_expected']]
    summ = dict(
        new_tests=len(tests), new_tests_as_expected=sum(t['as_expected'] for t in tests),
        k22_10_disagrees=[dict(test=t['test'], k22_10=t['k22_10'], structural=t['structural']) for t in tests if t['k22_10'] != t['structural']],
        earlier_tests=len(earlier), earlier_as_expected=sum(t['as_expected'] for t in earlier),
        k22_10_boolean_test_input=dict(path='I22-11 rows[0].labels_bound', stored=o['I22-11']['rows'][0]['labels_bound'],
                                       note='K22-10 flips this with `not`, so its boolean test changes null to true (a type change)'),
        earlier_indeterminate_preserved=[t['test'] for t in earlier if t['structural'] == 'indeterminate'],
        rules=dict(object_key_order='not compared', array_order='compared; same entries reordered = moved entries',
                   types='object, array, string, integer, float, boolean, null; boolean is not integer, 1 is not 1.0',
                   diagnostics="K22-10's declared fields and field_verdict(), unchanged"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'structural.json').write_text(json.dumps(dict(summary=summ, tests=tests, earlier=earlier), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
