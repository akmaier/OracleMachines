"""L22-09: cross-host comparability of truncated diagnostics, without guessing the missing text.
Inputs (stored, read only): I22-03 portable.json, I22-11 omission.json and K22-10's compare.json (its fresh-rerun field
comparisons, which keep both texts). K22-10's declared diagnostic fields, cut directions and caps are used unchanged.
  census    every instance of a declared field in the stored results: cut direction, cap, length, and its state
              complete                  shorter than the cap: nothing was cut;
              at cap, start visible     right cut at the cap: the exception type is visible, the end of the message
                                        may be missing;
              at cap, start missing     left cut at the cap: only a suffix is stored, the exception type is not
                                        visible unless the visible text starts with one at a line start;
              empty;
            and whether a complete exception line ('<Name>Error: ...' / '<Name>Exception: ...' from its start) is visible.
  regrade   each of K22-10's rerun field comparisons under a strict rule:
              equal (complete)             both texts below the cap and equal after K22-10's normalisation;
              equal stored text at a cut   equal after normalisation, but at least one text is at its cap: the stored
                                           texts agree, the full diagnostics are not established to agree;
              indeterminate                at a cap and one normalised text extends the other at the cut;
              different;
            K22-10's own verdict is kept beside it.
  inert     copies in memory: two full diagnostics that differ only before a left cut (ModuleNotFoundError /
            FileNotFoundError, same path) cut at 90 from the end -> identical stored suffixes; the same message
            from hosts with temporary directories of different length (cuts at different offsets, right and left);
            two complete messages from different hosts (path differences only). K22-10's field_verdict and the
            strict rule are both applied.
Output: experiments/results/l22-09-cut-census/census.json.
Run from the repository root: python3 -m experiments.claude_l22_09_cut_census
Written by Opus (Claude Opus 5.5) for todo.md task L22-09.
"""
from collections import Counter
import json
from pathlib import Path
import re

import experiments.claude_k22_10_scoped_compare as K

R = Path('experiments/results')
OUT = R / 'l22-09-cut-census'
EXC = re.compile(r'(?m)^(?:[A-Za-z_][\w.]*\.)?[A-Z]\w*(?:Error|Exception|Exit|Interrupt):')


def state(text, side, cap):
    if not text:
        return 'empty'
    if len(text) < cap:
        return 'complete'
    return 'at cap, start visible' if side == 'right' else 'at cap, start missing'


def instances(result, obj):
    for path, v in K.leaves(obj):
        if isinstance(v, str):
            spec = K.diag_spec(result, path)
            if spec:
                yield path, v, spec


def strict(a, b, side, cap):
    na, nb = K.norm_lines(a), K.norm_lines(b)
    at_cap = max(len(a), len(b)) >= cap
    if na == nb:
        return 'equal stored text at a cut' if at_cap else 'equal (complete)'
    ta, tb = '\n'.join(na), '\n'.join(nb)
    if at_cap and ((side == 'left' and (ta.endswith(tb) or tb.endswith(ta))) or (side == 'right' and (ta.startswith(tb) or tb.startswith(ta)))):
        return 'indeterminate'
    return 'different'


def census():
    rows = []
    for result, f in (('I22-03', 'i22-03-rup-portable/portable.json'), ('I22-11', 'i22-11-dependency-omission/omission.json')):
        for path, v, (side, cap) in instances(result, json.loads((R / f).read_bytes())):
            st = state(v, side, cap)
            exc = bool(EXC.search(v))
            rows.append(dict(result=result, path=list(path), cut=side, cap=cap, length=len(v), state=st,
                             exception_line_visible=exc, complete_exception=st == 'complete' and exc))
    return rows


def regrade():
    d = json.loads((R / 'k22-10-scoped-compare/compare.json').read_bytes())
    out = []
    for result, v in d['rerun'].items():
        for f in v['fields']:
            if f['kind'] != 'diagnostic':
                continue
            cap = next(c for r, p, sd, c in K.DIAG if r == result and K.match(tuple(f['path']), p))
            out.append(dict(result=result, path=f['path'], cut=f['truncation'], cap=cap, lengths=[len(f['a']), len(f['b'])],
                            k22_10=f['verdict'], strict=strict(f['a'], f['b'], f['truncation'], cap),
                            exception_line_visible=[bool(EXC.search(f['a'])), bool(EXC.search(f['b']))]))
    return out


def inert():
    out = []

    def case(name, a, b, side, cap, expect):
        k, _ = K.field_verdict(a, b, side, cap)
        s = strict(a, b, side, cap)
        out.append(dict(case=name, cut=side, cap=cap, a=a, b=b, k22_10=k, strict=s, expected_strict=expect, ok=s == expect))
    msg = ": [Errno 2] No such file or directory: '/var/T/tmpABCDEFGH/omit14/verifier/verify_certificate_v11.py'"
    fa, fb = 'FileNotFoundError' + msg, 'ModuleNotFoundError' + msg
    case('left cut at 90: FileNotFoundError and ModuleNotFoundError with the same path give one stored suffix', fa[-90:], fb[-90:], 'left', 90,
         'equal stored text at a cut')
    host = lambda t: 'FileNotFoundError' + f": [Errno 2] No such file or directory: '/private/var/folders/xy/{t}/T/tmp/omit14/verifier/verify_certificate_v11.py'"
    a, b = host('a' * 8), host('b' * 40)
    case('left cut at 90, hosts with temporary roots of different length (the window shifts)', a[-90:], b[-90:], 'left', 90, 'indeterminate')
    a, b = host('a' * 8) + ' (attempt 1)', host('b' * 40)
    case('left cut at 90, different text after the cut point', a[-90:], b[-90:], 'left', 90, 'different')
    a = host('a' * 8)
    b = (a + ' while replaying ' + 'x' * 200)[:200]
    case('right cut at 200: a complete message against the same start cut at the cap', a, b, 'right', 200, 'indeterminate')
    a, b = host('a' * 8), host('b' * 8)
    case('two complete messages, macOS temporary roots differ (/var/folders/<xy>/<id>/T/...)', a, b, 'right', 200, 'equal (complete)')
    a, b = host('a' * 8), host('a' * 8).replace('omit14', 'omit15')
    case('two complete messages, another copy directory (omit14 / omit15) inside the copy root: erased by the copy-root rule', a, b, 'right', 200,
         'equal (complete)')
    a, b = "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/tmpAAAA/x.rup'", "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/tmpBBBB/x.rup'"
    case('two complete messages, temporary paths only', a, b, 'right', 200, 'equal (complete)')
    return out


def main():
    cen = census()
    reg = regrade()
    ine = inert()
    assert all(c['ok'] for c in ine), [c for c in ine if not c['ok']]
    summ = dict(
        census=dict(instances=len(cen),
                    by_result_cut_cap_state=dict(sorted(Counter(f"{r['result']} / {r['cut']} cut at {r['cap']} / {r['state']}" for r in cen).items())),
                    complete_exceptions=sum(r['complete_exception'] for r in cen),
                    exception_line_visible_at_cap=sum(r['exception_line_visible'] for r in cen if r['state'].startswith('at cap')),
                    at_cap=sum(r['state'].startswith('at cap') for r in cen)),
        k22_10_rerun_regrade=dict(fields=len(reg), by_cut_cap_and_verdict=dict(sorted(Counter(f"{r['result']} / {r['cut']} cut at {r['cap']} / K22-10 {r['k22_10']} / strict {r['strict']}" for r in reg).items())),
                                  changed=[dict(result=r['result'], path=r['path'], k22_10=r['k22_10'], strict=r['strict'], lengths=r['lengths']) for r in reg if r['k22_10'] != r['strict'] and not (r['k22_10'] == 'equal after normalisation' and r['strict'] == 'equal (complete)')]),
        inert=[dict(case=c['case'], k22_10=c['k22_10'], strict=c['strict']) for c in ine])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'census.json').write_text(json.dumps(dict(summary=summ, census=cen, regrade=reg, inert=ine), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
