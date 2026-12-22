"""K22-10: J22-11's portability comparison with its normalisation limited to known diagnostic fields.
J22-11 normalised every string of a result (so a multi-line ID list collapsed to its last line), kept only the last
line of a diagnostic (so a conflicting earlier line vanished) and completed a left-truncated exception name from the
first known type ending in the visible suffix (ModuleNotFoundError and FileNotFoundError share one). Here:
  fields       only these diagnostic fields are normalised; every other value is compared exactly:
                 I22-03  faults[*].check_saved.error (last stderr line, cut at 200: right-truncated)
                         summary.check_saved_on_faults.<fault>[1] (the same, cut at 70: right-truncated)
                 I22-11  rows[*].stderr_tail (last stderr line, cut at 200: right-truncated)
                         rows[*].detail (the classified error line, cut at 200: right-truncated)
                         rows[*].failed_replays[*][2] (stderr tail, cut at 90 from the end: left-truncated)
  lines        a diagnostic is compared line by line; per line only temporary paths (-> <tmp>), a copy root before
               verifier/ or experiments/ (-> <root>/), an interpreter prefix (-> <python>: ) and Python's suggestion
               suffix are replaced, and pure caret / tilde lines dropped; no line is discarded otherwise, and every
               line that still differs is listed;
  verdict      per field: equal (raw), equal after normalisation, different, or indeterminate -- a field that may be
               truncated and whose normalised texts differ only by more or less text at the cut (one is a suffix,
               for a left cut, or a prefix, for a right cut, of the other); per result: different if any exact field or
               any diagnostic differs, indeterminate if none differs but one is indeterminate, else equal.
Inputs: the stored I22-03 / I22-11 results against fresh reruns in disposable minimal copies (J22-11's fresh(),
unchanged), and test copies of the stored results: a conflicting earlier line, two exception types with a shared
suffix (truncated against Module / File), a multi-line structured ID field, changed flags (a boolean and an option in
a diagnostic), and J22-11's original eight perturbations (captured from its unchanged perturb()). J22-11's verdict is
reported beside each.
Output: experiments/results/k22-10-scoped-compare/compare.json.
Run from the repository root: python3 -m experiments.claude_k22_10_scoped_compare     (about 20 min: two fresh reruns)
Written by Opus (Claude Opus 5.5) for todo.md task K22-10.
"""
import copy
import difflib
import json
from pathlib import Path
import re
import sys

import experiments.claude_j22_11_semantic_compare as J
from experiments.claude_h22_11_x253_portable import DEPS as H22_11_DEPS

R = Path('experiments/results')
OUT = R / 'k22-10-scoped-compare'
I22_03 = R / 'i22-03-rup-portable/portable.json'
I22_11 = R / 'i22-11-dependency-omission/omission.json'
# (result, path pattern over (key / index) tuples, truncation side, cap)
DIAG = [
    ('I22-03', ('faults', int, 'check_saved', 'error'), 'right', 200),
    ('I22-03', ('summary', 'check_saved_on_faults', str, 1), 'right', 70),
    ('I22-11', ('rows', int, 'stderr_tail'), 'right', 200),
    ('I22-11', ('rows', int, 'detail'), 'right', 200),
    ('I22-11', ('rows', int, 'failed_replays', int, 2), 'left', 90),
]


def leaves(x, path=()):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, path + (k,))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, path + (i,))
    else:
        yield path, x


def match(path, pat):
    """pattern elements: a literal key / index, or the type int / str for any index / key"""
    return len(path) == len(pat) and all((isinstance(q, type) and isinstance(p, q) and not isinstance(p, bool)) or p == q
                                         for p, q in zip(path, pat))


def diag_spec(result, path):
    for r, pat, side, cap in DIAG:
        if r == result and match(path, pat):
            return side, cap
    return None


def norm_line(s):
    s = J.TMP.sub('<tmp>', s)
    s = J.ROOT.sub('<root>/', s)
    s = J.PY.sub('<python>: ', s)
    return J.SUGGEST.sub('', s)


def norm_lines(s):
    return [norm_line(l) for l in s.splitlines() if not re.fullmatch(r'\s*[\^~]+\s*', l)]


def field_verdict(a, b, side, cap):
    if a == b:
        return 'equal', []
    la, lb = norm_lines(a), norm_lines(b)
    if la == lb:
        return 'equal after normalisation', []
    changed = [l for l in difflib.ndiff(la, lb) if l[:2] in ('- ', '+ ')]
    ta, tb = '\n'.join(la), '\n'.join(lb)
    may_cut = max(len(a), len(b)) >= cap
    if may_cut and ((side == 'left' and (ta.endswith(tb) or tb.endswith(ta))) or (side == 'right' and (ta.startswith(tb) or tb.startswith(ta)))):
        return 'indeterminate', changed
    return 'different', changed


def compare(result, raw_a, raw_b):
    a, b = json.loads(raw_a), json.loads(raw_b)
    la, lb = dict(leaves(a)), dict(leaves(b))
    fields = []
    for p in sorted(set(la) | set(lb), key=lambda t: json.dumps(t)):
        if p not in la or p not in lb:
            fields.append(dict(path=list(p), kind='exact', verdict='different', note='only on one side'))
            continue
        x, y = la[p], lb[p]
        spec = diag_spec(result, p) if isinstance(x, str) and isinstance(y, str) else None
        if spec:
            v, changed = field_verdict(x, y, *spec)
            if v != 'equal':
                fields.append(dict(path=list(p), kind='diagnostic', truncation=spec[0], verdict=v, a=x, b=y, changed_lines=changed))
        elif x != y or type(x) is not type(y):
            fields.append(dict(path=list(p), kind='exact', verdict='different', a=x, b=y))
    vs = {f['verdict'] for f in fields}
    overall = 'different' if 'different' in vs else 'indeterminate' if 'indeterminate' in vs else 'equal'
    return dict(raw_equal=raw_a == raw_b, verdict=overall, fields_not_raw_equal=len(fields),
                by_verdict={v: sum(f['verdict'] == v for f in fields) for v in sorted(vs)}, fields=fields)


def j11(raw_a, raw_b):
    return 'equal' if J.compare(raw_a, raw_b)['semantic_equal'] else 'different'


def set_path(o, path, value):
    cur = o
    for k in path[:-1]:
        cur = cur[k]
    cur[path[-1]] = value


def tests(stored03, stored11):
    o03, o11 = json.loads(stored03), json.loads(stored11)
    out = []

    def case(name, result, base, changed, expect):
        a, b = json.dumps(base, indent=1), json.dumps(changed, indent=1)
        c = compare(result, a, b)
        out.append(dict(test=name, result=result, verdict=c['verdict'], expected=expect, as_expected=c['verdict'] == expect,
                        j22_11=j11(a, b), changed_lines=[l for f in c['fields'] for l in f.get('changed_lines', [])][:6]))

    # conflicting earlier text: an extra earlier line before the same exception line
    i = next(k for k, f in enumerate(o03['faults']) if f['check_saved']['error'].startswith('FileNotFoundError'))
    b = copy.deepcopy(o03)
    b['faults'][i]['check_saved']['error'] = 'REJECT: proof accepted\n' + o03['faults'][i]['check_saved']['error']
    case('conflicting earlier line before the exception line', 'I22-03', o03, b, 'different')
    # two exception types sharing a suffix: a left-truncated tail against each full name
    r = next(k for k, x in enumerate(o11['rows']) if x['failed_replays'])
    head = ": [Errno 2] No such file or directory: '"
    path = '/v/T/tmpQQQQ/' + 'w' * (90 - len('otFoundError') - len(head) - len("/v/T/tmpQQQQ/.rup'")) + '.rup'
    msg = f"{head}{path}'"
    tail = ('FileNotFoundError' + msg)[-90:]                  # a 90-character tail that starts inside 'NotFoundError'
    assert tail.startswith('otFoundError'), tail[:20]
    base = copy.deepcopy(o11)
    base['rows'][r]['failed_replays'][0][2] = tail
    for full in ('FileNotFoundError', 'ModuleNotFoundError'):
        b = copy.deepcopy(base)
        b['rows'][r]['failed_replays'][0][2] = full + msg.replace('tmpQQQQ', 'tmpRRRR')
        case(f"left-truncated tail 'otFoundError: ...' against full {full}", 'I22-11', base, b, 'indeterminate')
    b = copy.deepcopy(o11)
    b['rows'][r]['failed_replays'][0][2] = 'FileNotFoundError' + msg
    a = copy.deepcopy(o11)
    a['rows'][r]['failed_replays'][0][2] = 'ModuleNotFoundError' + msg
    case('full FileNotFoundError against full ModuleNotFoundError', 'I22-11', a, b, 'different')
    # multi-line structured IDs in an exact field
    a, b = copy.deepcopy(o11), copy.deepcopy(o11)
    a['rows'][0]['outcome'] = 'random3__200_1\nrandom3__200_2'
    b['rows'][0]['outcome'] = 'random3__200_9\nrandom3__200_2'
    case('multi-line structured ID field (exact), first ID changed', 'I22-11', a, b, 'different')
    a, b = copy.deepcopy(o11), copy.deepcopy(o11)
    a['rows'][0]['detail'] = 'random3__200_1\nrandom3__200_2'
    b['rows'][0]['detail'] = 'random3__200_9\nrandom3__200_2'
    case('multi-line structured ID in a diagnostic field, first ID changed', 'I22-11', a, b, 'different')
    # changed flags
    b = copy.deepcopy(o11)
    b['rows'][0]['labels_bound'] = not o11['rows'][0]['labels_bound']
    case('boolean flag flipped (labels_bound)', 'I22-11', o11, b, 'different')
    a, b = copy.deepcopy(o11), copy.deepcopy(o11)
    a['rows'][0]['stderr_tail'] = '<python>: error: unrecognized arguments: --strict'
    b['rows'][0]['stderr_tail'] = '<python>: error: unrecognized arguments: --fast'
    case('option flag changed inside a diagnostic', 'I22-11', a, b, 'different')
    # J22-11's original eight perturbations, captured from its unchanged perturb()
    pairs = []
    orig = J.compare
    def capture(x, y):
        pairs.append((x, y))
        return orig(x, y)
    J.compare = capture
    try:
        for result, raw in (('I22-03', stored03), ('I22-11', stored11)):
            pairs.clear()
            res = J.perturb(raw, result)
            for (t, v), (x, y) in zip(res.items(), list(pairs)):
                c = compare(result, x, y)
                exp = 'equal' if v['expected_semantic_equal'] else 'different'
                out.append(dict(test=f'J22-11 perturbation: {t}', result=result, verdict=c['verdict'], expected=exp, as_expected=c['verdict'] == exp,
                                j22_11='equal' if v['semantic_equal'] else 'different', raw_equal=c['raw_equal'],
                                changed_lines=[l for f in c['fields'] for l in f.get('changed_lines', [])][:6]))
    finally:
        J.compare = orig
    return out


def main():
    stored03, stored11 = I22_03.read_bytes(), I22_11.read_bytes()
    ts = tests(stored03, stored11)
    assert all(t['as_expected'] for t in ts), [t for t in ts if not t['as_expected']]
    if sys.argv[1:] == ['tests']:
        print(json.dumps(ts, indent=1))
        return
    i03 = json.loads(stored03)
    new03 = J.fresh(i03['dependencies'], ['experiments.claude_i22_03_rup_portable', 'run'], I22_03)
    new11 = J.fresh(['experiments/claude_i22_11_dependency_omission.py', *H22_11_DEPS], ['experiments.claude_i22_11_dependency_omission'], I22_11)
    assert I22_03.read_bytes() == stored03 and I22_11.read_bytes() == stored11
    rerun = {'I22-03': compare('I22-03', stored03, new03), 'I22-11': compare('I22-11', stored11, new11)}
    j = {'I22-03': j11(stored03, new03), 'I22-11': j11(stored11, new11)}
    summ = dict(rerun={k: dict(raw_equal=v['raw_equal'], verdict=v['verdict'], by_verdict=v['by_verdict'], j22_11=j[k]) for k, v in rerun.items()},
                tests=len(ts), tests_as_expected=sum(t['as_expected'] for t in ts),
                j22_11_differs_from_k22_10=[dict(test=t['test'], k22_10=t['verdict'], j22_11=t['j22_11']) for t in ts if t['verdict'] != t['j22_11']],
                diagnostic_fields=[dict(result=r, path=[getattr(p, '__name__', p) for p in pat], truncation=s, cap=c) for r, pat, s, c in DIAG],
                stored_results_untouched=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'compare.json').write_text(json.dumps(dict(summary=summ, rerun=rerun, tests=ts), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
