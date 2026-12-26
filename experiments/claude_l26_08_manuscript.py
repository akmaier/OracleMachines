"""L26-08: the numerical claims of the historical timing and pairing paragraphs of manuscript section 13.44 ("Which
archived answers can we reproduce?"), from "Can the same evidence have different times?" to the end of the section,
checked against the verified L26 table and the records it rests on. The manuscript is read only (sha256 pinned).
Each statement is located by a quoted anchor (its line number in the pinned file), lists its numbers and denominator,
names its source files and fields, and is recomputed from those sources. Verdicts:
  supported                 every number recomputes and the wording matches the source
  supported; wording        the numbers recompute, but the wording misstates a population or omits a denominator
  outside the L26 table     the number comes from an earlier accepted review not covered by L26; only the parts that
                            the L26 sources reach (totals, denominators) are recomputed
  superseded                accurate for the record it describes, but a later result (pending review) changes it
Each flagged statement carries a concise recommended correction. Nothing in the manuscript is changed.
Outputs: experiments/results/l26-08-manuscript/{claims.csv, review.json}
Run from the repository root: python3 -B -m experiments.claude_l26_08_manuscript
Written by Opus (Claude Opus 5.5) for todo.md task L26-08.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path

TEX = ('paper/bounded_domain_sat_and_amortized_reasoning.tex',
       '4eb5cfd6c09beb8f9489918b7afab360389e4bf7496afd0debb39acc93c8efd3')
R = 'experiments/results/'
PINS = {'l26-06-report/report.json': '99ad42839bcdaeb7b0163f13ba745a745584d443829266d89bd1d0be97f93880',
        'l26-03-exclusions/overruns.csv': '79667d21040c7e3b85b03fa40f77ca2db125fdfc3517c51c6b440edf954014db',
        'l26-03-exclusions/summary.json': '7ff31656d868d7c1c1dd4bbd201918c4cde44f631254580ad99437332142dea8',
        'l26-01-export/controls.json': '3f691b74224b9ffe5b59c68c4eef72abb7418c9fcbf964da490535265adb8232',
        'k26-04-eligibility/pairs.csv': 'ab34a717dd8d2772aef8a826516c7f6b0901d9155a872babdf86da85fd02639a',
        'k26-04-eligibility/selected.csv': 'daeaa846ff015b4f2e773e193f668b2fa96387e9dc39ce1ee50b303aca73c77f',
        'k26-01-complete-changes/changes.csv': '5774895a6e286e56ffa27d8833c3f8282bebe14882674bdd60e9a11491a9662e',
        'i26-07-corrected-tables/changes.csv': 'f39dcc1cc9255e4d5a12dd0c71b8c2d0101643109d858713677fa35875299cd9',
        'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'i26-02-verified-vs-selected/positions.csv':
        'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4',
        'cnf-opus-dec26-evening-review/controls.json':
        '13a65d8208a4af2a8b77b52f6888ae6a05b4766ffbf136a3e117f585a914a7f6',
        'cnf-opus-dec26-evening-review/history.json':
        '310b1064265f44dbffe80ea2f2718a26325a7da41ad4a3e810e026a0e365bb70'}
OUT = Path(R) / 'l26-08-manuscript'
START = r'\paragraph{Can the same evidence have different times?}'


def load(p):
    b = Path(R + p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    t = b.decode()
    return json.loads(t) if p.endswith('.json') else list(csv.DictReader(io.StringIO(t)))


def main():
    tex = Path(TEX[0]).read_bytes()
    assert sha256(tex).hexdigest() == TEX[1]
    lines = tex.decode().splitlines()
    start = next(i for i, x in enumerate(lines) if x.strip() == START)
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(('\\subsection', '\\section')))
    scope = lines[start:end]
    flat = ' '.join(x.strip() for x in scope)

    def where(anchor):
        assert anchor in flat, anchor
        for i in range(len(scope)):  # first line where the anchor begins (anchors may wrap)
            if ' '.join(x.strip() for x in scope[i:i + 4]).find(anchor) == 0 or \
                    anchor in ' '.join(x.strip() for x in scope[i:i + 4]) and anchor not in \
                    ' '.join(x.strip() for x in scope[i + 1:i + 4]):
                return start + i + 1
        raise AssertionError(anchor)

    rep = load('l26-06-report/report.json')
    named = rep['named_counts']
    rows = {r['population']: r for r in rep['rows']}
    over = load('l26-03-exclusions/overruns.csv')
    l3 = load('l26-03-exclusions/summary.json')
    l1c = load('l26-01-export/controls.json')
    pairs = load('k26-04-eligibility/pairs.csv')
    sel = load('k26-04-eligibility/selected.csv')
    ch = load('k26-01-complete-changes/changes.csv')
    legacy = load('i26-07-corrected-tables/changes.csv')
    pos = load('i26-01-log-sections/positions.csv')
    i2 = load('i26-02-verified-vs-selected/positions.csv')
    j2 = {r['id']: r for r in load('j26-02-selected-times/originals.csv')}
    f25 = load('f25-08-companion/companion.csv')
    ev = load('cnf-opus-dec26-evening-review/controls.json')
    hist = load('cnf-opus-dec26-evening-review/history.json')

    def n(cat, v, vd=None):
        return named[cat][f'{v} SAT'] + named[cat][f'{v} UNSAT'] if vd is None else named[cat][f'{v} {vd}']

    s = lambda p: Decimal(p['clock_plus_checker'])  # noqa: E731
    fit = [p for p in pos if p['cls'] == 'fit']
    verified = [q for q in i2 if q['relation'].startswith('verified')]
    selfiles = [q for q in verified if q['relation'].startswith('verified, selected files')]
    selcall = {q['source'] for q in i2 if q['relation'] == 'verified, selected files, selected call'}
    diff = [q for q in verified if q['relation'] == 'verified, different files']
    timed_ids = {r['id'] for r in sel}
    not_selcall = sorted(j2[i]['id'] for i in timed_ids if j2[i]['source'] not in selcall)
    over_by = {}
    for o in over:
        over_by.setdefault(o['original'], []).append(o)
    ch_by = {(c['table'], c['key'], c['field']): c for c in ch}
    on = [p for p in pairs if p['population'] == 'checked']
    off = [p for p in pairs if p['population'] == 'AS9']
    unfinished_checked = sum(p['cls'] in ('timeout', 'deadline') and p['in_312'] == 'True' for p in pos)
    rows_checked = sum(p['in_312'] == 'True' for p in pos)
    originals_with_rows = 312 - n('timing_category', 'missing')

    S = []

    def claim(para, anchor, numbers, denominator, source, computed, ok, verdict='supported', fix=''):
        assert ok, (anchor, computed)
        S.append(dict(paragraph=para, line=where(anchor), statement=anchor, numbers=numbers, denominator=denominator,
                      source=source, recomputed=computed, verdict=verdict, recommendation=fix))

    P1, P2, P3 = 'Can the same evidence have different times?', 'What can we tell from one call per input?', \
        'Does a replacement preserve the timing evidence?'
    P4, P5, P6 = 'Restoring the 16 sets with serial readings', 'What can we compare under a common budget?', \
        '(continued) explicit pairs'
    P7, P8, P9 = '(continued) closest sums and overruns', '(continued) change log', '(continued) replay and exporter'

    claim(P1, 'All 215 timed inputs have a qualifying call with files matching the selected set.', '215', '215 timed',
          'i26-02 positions.csv relation (verified, selected files ...)',
          f"{len({q['source'] for q in selfiles})} originals", len({q['source'] for q in selfiles}) == 215)
    claim(P1, 'For 213 the receipt names such a call.', '213; 2 UNSAT', '215 timed',
          "i26-02 positions.csv relation 'verified, selected files, selected call'; j26-02 originals.csv",
          f'{len(selcall)}; others {not_selcall} ({[j2[i]["verdict"] for i in not_selcall]})',
          len(selcall) == 213 and [j2[i]['verdict'] for i in not_selcall] == ['UNSAT', 'UNSAT'])
    t = {i: (sorted(o['sum'] for o in over_by[i] if o['position'].startswith('d17-02')), j2[i]['timing_clock_plus_checker'])
         for i in not_selcall}
    claim(P1, '02582\\_\\_v7k23t} & 12.156 & 8.317', '12.156, 8.317; 11.923, 8.547', 'two originals',
          'l26-03 overruns.csv sum (D17-02 rows); j26-02 originals.csv timing_clock_plus_checker',
          str(t), t == {'02582': (['12.156'], '8.317'), '02830': (['11.923'], '8.547')})
    claim(P1, 'The ten-second comparison credits the S19-02 calls.', '', 'two originals', 'j26-02 originals.csv timing_call',
          str({i: j2[i]['timing_call'] for i in not_selcall}),
          all(j2[i]['timing_call'].startswith('s19-02') for i in not_selcall))

    claim(P2, 'Total & 123 & 92', '123, 92', '215 chosen calls', 'l26-06 report.json named_counts.mode',
          f"{n('mode', 'pooled', 'SAT') + n('mode', 'serial', 'SAT')} / "
          f"{n('mode', 'pooled', 'UNSAT') + n('mode', 'serial', 'UNSAT')}",
          (n('mode', 'pooled', 'SAT') + n('mode', 'serial', 'SAT'),
           n('mode', 'pooled', 'UNSAT') + n('mode', 'serial', 'UNSAT')) == (123, 92), 'outside the L26 table',
          'The four identification rows (2/0, 0/2, 3/0, 118/90) come from the Dec 25 evening review; only the '
          'totals are in the L26 table. No change needed.')
    claim(P2, 'None of these 215 calls has a recorded exit code.', '0 of 215', '215 selected calls',
          'k26-04 selected.csv missing', f"{sum('exit' in r['missing'].split(';') for r in sel)} missing an exit",
          sum('exit' in r['missing'].split(';') for r in sel) == 215)
    claim(P2, 'The five clean exits elsewhere in the 282 rows', '5; 282', '282 fit rows on checked originals',
          "i26-01 positions.csv cls 'fit' and in_312; i26-02 positions.csv 'no verified record'",
          f"{sum(p['in_312'] == 'True' for p in fit)} fit rows on checked; "
          f"{sum(q['relation'] == 'no verified record' for q in i2)} unmatched",
          sum(p['in_312'] == 'True' for p in fit) == 282, 'supported; wording',
          "Name the denominator: 'The five clean exits occur among the 30 unmatched calls in the 282 timed rows "
          "on checked originals.' (The count of five comes from the Dec 25 noon review.)")
    tf = Counter(r['total_field'] for r in f25)
    claim(P2, 'present for nine chosen calls. Of the 206 blanks, 203 have a recorded sum under \\texttt{total}.',
          '9; 206; 203; 3', '215 chosen calls', 'f25-08 companion.csv total_field', str(dict(tf)),
          tf == {'total_cpu': 9, 'total': 203, 'components only': 3})
    claim(P2, 'leaving the 199 pooled checker readings', '199', '215 chosen calls', 'l26-06 named_counts.mode',
          str(n('mode', 'pooled')), n('mode', 'pooled') == 199)

    claim(P3, 'Serial & 16 & 3 & 1', '16; 199; 215', '215 timed', 'l26-06 named_counts.mode',
          f"serial {n('mode', 'serial')}, pooled {n('mode', 'pooled')}",
          (n('mode', 'serial'), n('mode', 'pooled')) == (16, 199), 'outside the L26 table',
          'Only the Originals column is in the L26 table; the omission columns come from the Dec 26 midnight review. '
          'No change needed.')
    claim(P4, 'The original checkers accepted all nine models and seven certificates', '9; 7', '16 serial',
          'l26-06 named_counts.mode serial by verdict',
          f"{n('mode', 'serial', 'SAT')} SAT / {n('mode', 'serial', 'UNSAT')} UNSAT",
          (n('mode', 'serial', 'SAT'), n('mode', 'serial', 'UNSAT')) == (9, 7))
    claim(P4, 'Fourteen receipts refer to the selected call. For two inputs we matched identical bytes from a different '
          'run. None of the 16 selected calls has a recorded worker exit.', '14; 2; 0 of 16', '16 serial',
          'i26-02 positions.csv; j26-02 originals.csv timing; k26-04 selected.csv missing',
          f"the two without a selected-call receipt ({not_selcall}) are "
          f"{[j2[i]['timing'] for i in not_selcall]}",
          all(j2[i]['timing'].endswith('serial') for i in not_selcall))

    claim(P5, 'We matched all 480 rows of the eight historical logs to their originals.', '480',
          '480 rows; 312 checked originals',
          'l26-06 report row Calls in the eight timing logs; i26-01 positions.csv in_312',
          f'{rows_checked} rows on {originals_with_rows} checked originals; {480 - rows_checked} on 12 AS9 inputs',
          rows_checked == 408 and originals_with_rows == 220, 'supported; wording',
          "72 of the 480 rows are on AS9 inputs, not originals. Suggest: 'We matched all 480 rows of the eight "
          "historical logs to their inputs: 408 rows to 220 of the 312 checked originals and 72 to twelve AS9 "
          "inputs.'")
    tab = {k: (n('mode', k, 'SAT'), n('mode', k, 'UNSAT')) for k in ('pooled', 'serial')}
    tab.update({k: (n('timing_category', k, 'SAT'), n('timing_category', k, 'UNSAT'))
                for k in ('completed over budget', 'unfinished only', 'missing')})
    claim(P5, 'Within budget, pooled checker & 114 & 85 & 199', '114/85/199, 9/7/16, 1/3/4, 0/1/1, 45/47/92, '
          '169/143/312', '312 checked originals', 'l26-06 report.json named_counts (mode, timing_category)', str(tab),
          tab == {'pooled': (114, 85), 'serial': (9, 7), 'completed over budget': (1, 3), 'unfinished only': (0, 1),
                  'missing': (45, 47)} and (rows['Checked originals']['SAT'], rows['Checked originals']['UNSAT'])
          == (169, 143), 'supported; wording',
          "'Timeouts only' is right for this input (nine timeouts, no deadline), but the category counts any "
          "unfinished call; 'Unfinished calls only' matches the source label.")
    claim(P5, 'An input with a completed call over budget and a timeout appears in the third row unless it also has a '
          'qualifying call.', '', '4 in the third row', 'l26-03 summary.json overruns; l26-03 inputs.csv',
          str(l3['overruns']['excluded_originals']), len(l3['overruns']['excluded_originals']) == 4)
    total = ch_by[('h26-04-union-by-log/union.json', '(summary)', 'rows.total')]
    claim(P5, 'explain the difference between the 399 rows in the initial comparison and the full 480.', '399; 480; 9; 72',
          '480 rows', "k26-01 changes.csv rows.total; i26-01 positions.csv section 'r1901.rows'",
          f"{total['frozen']} -> {total['corrected']}; r1901 {sum(p['section'] == 'r1901.rows' for p in pos)}; "
          f"outside {sum(p['in_312'] != 'True' for p in pos)}",
          (total['frozen'], total['corrected']) == ('399', '480') and
          sum(p['section'] == 'r1901.rows' for p in pos) == 9 and sum(p['in_312'] != 'True' for p in pos) == 72)
    r19 = [p for p in pos if p['section'] == 'r1901.rows']
    claim(P5, 'The section header identifies the input.', '', '9 rows', 'i26-01 positions.csv digest_source',
          str(Counter(p['digest_source'] for p in r19)),
          {p['digest_source'] for p in r19} == {'section header r1901.source_sha256'} and
          len({p['digest'] for p in r19}) == 1)
    claim(P5, 'Of 252 calls with verified records, 246 used the selected files.', '252; 246; 6; 3; 215',
          '282 timed rows on checked originals', 'i26-02 positions.csv relation, source',
          f"{len(verified)} verified, {len(selfiles)} selected files, {len(diff)} different on "
          f"{len({q['source'] for q in diff})} inputs; originals {len({q['source'] for q in verified})} / "
          f"{len({q['source'] for q in selfiles})}",
          (len(verified), len(selfiles), len(diff), len({q['source'] for q in diff}),
           len({q['source'] for q in verified}), len({q['source'] for q in selfiles})) == (252, 246, 6, 3, 215, 215),
          'supported; wording', "Name the denominator: 'Of the 282 timed rows on checked originals, 252 have "
                                "verified records ...'")
    k = Counter(r['comparator_kind'] for r in sel)
    cls = Counter(r['comparator_class'] for r in sel if r['comparator_kind'] == 'paired')
    claim(P5, 'Among the selected calls, only three had an explicitly paired second arm. All three second arms timed '
          'out.', '3', '215 selected calls', 'k26-04 selected.csv comparator_kind, comparator_class',
          f"paired {k['paired']}; partner classes {dict(cls)}", k['paired'] == 3 and cls == {'timeout': 3},
          'supported; wording', "Name the denominator: 'Among the 215 selected calls, only three ...'")
    claim(P5, 'No paired row records a worker exit', '0', '60 pairs and 3 selected pairs',
          'k26-04 pairs.csv missing; selected.csv missing',
          f"pairs without an exit {sum('exit' in p['missing'].split(';') for p in pairs)} of {len(pairs)}",
          all('exit' in p['missing'].split(';') for p in pairs))

    oc = Counter(p['outcome'] for p in on)
    claim(P6, 'Counting all repetitions gives 60 explicit pairs.', '60; 24; 3 SAT + 1 UNSAT; 9; 4; 11; 30',
          '60 pairs', 'k26-04 pairs.csv population, original, verdict, outcome, both_completed',
          f"{len(pairs)}; checked {len(on)} on {dict(Counter({p['original']: p['verdict'] for p in on}.values()))}; "
          f"{dict(oc)}; AS9 {dict(Counter(p['outcome'] for p in off))}",
          len(pairs) == 60 and len(on) == 24 and Counter({p['original']: p['verdict'] for p in on}.values()) ==
          {'SAT': 3, 'UNSAT': 1} and oc == {'fit / timeout': 9, 'over / timeout': 4, 'timeout / timeout': 11} and
          sum(p['both_completed'] == 'True' for p in off) == 30 and sum(p['both_completed'] == 'True' for p in on) == 0,
          'supported; wording', "Complete the other denominator: 'The other 36 pairs, on twelve AS9 inputs, "
                                "include all 30 with two completed calls and six with two timeouts.'")
    fc = [p for p in fit if p['clock_plus_checker']]
    claim(P7, 'The closest completed sums on either side of the ten-second budget were 9.835 and 10.135 seconds.',
          '9.835; 10.135', 'all completed calls in the 480 rows', 'i26-01 positions.csv clock_plus_checker by cls',
          f"max fit {max(map(s, fc))}; min over {min(Decimal(o['sum']) for o in over)}",
          str(max(map(s, fc))) == '9.835' and str(min(Decimal(o['sum']) for o in over)) == '10.135')
    claim(P7, 'Seventeen calls exceeded the budget. Seven of those calls belong to two originals', '17; 7; 2; 10; 4',
          '17 over-budget calls', 'l26-03 summary.json overruns', json.dumps(
              {x: l3['overruns'][x] for x in ('total', 'rows_on_timed', 'timed_originals', 'rows_on_excluded',
                                              'excluded_originals')}),
          (l3['overruns']['total'], l3['overruns']['rows_on_timed'], len(l3['overruns']['timed_originals']),
           l3['overruns']['rows_on_excluded'], len(l3['overruns']['excluded_originals'])) == (17, 7, 2, 10, 4))
    to = ch_by[('h26-04-union-by-log/union.json', '(summary)', 'rows.by_reason.failed: timeout')]
    claim(P8, 'The original change log documented 17 corrections.', '17; 6; 71 -> 92; 23', '23 changes',
          'i26-07 changes.csv; k26-01 changes.csv (frozen, corrected)',
          f"legacy {len(legacy)}; complete {len(ch)}; timeout {to['frozen']} -> {to['corrected']}",
          len(legacy) == 17 and len(ch) == 23 and (to['frozen'], to['corrected']) == ('71', '92'))
    rej = ev['rejected']
    claim(P8, 'It rejected all 14 altered copies, including a timeout substituted from the next trial on the same arm '
          'and removal of an input digest.', '14', '14 reviewer copies (9 noon, 5 afternoon)',
          'evening controls.json rejected; J26-08 NOON (wrong partner: line 2 -> line 3, v7k25 timeout)',
          f"{len(rej)} rejected, exits {sorted({r['exit'] for r in rej.values()})}; 'remove input digest' fails at "
          f"{rej['remove input digest']['failed']}",
          len(rej) == 14 and all(r['exit'] == 1 for r in rej.values()), 'supported; wording',
          "'removal of an input digest' was the removal of one input file's digest from the tables.json manifest, "
          "not from a row. Suggest: '... and removal of an input file's digest from the manifest.'")
    claim(P9, 'We reproduced both reader reports with 56 working files and 53 historical Git objects.', '56; 53',
          '', 'evening history.json; l26-04 scope.json', f"{hist['working_files']} files; "
          f"{sum(hist['objects'].values())} objects", hist['working_files'] == 56 and sum(hist['objects'].values()) == 53)
    leg = l1c['cases']['two legacy copies']
    claim(P9, 'The exporter nevertheless took the count of 23 from another file and labelled the second copy complete.',
          '23', '', 'evening controls.json exports; l26-01 controls.json two legacy copies',
          f"K26-08: {ev['exports']['legacy_in_companion_slot']['status']!r}; L26-01: exit {leg['exporter_exit']}, "
          f"total {leg['change_log']['total']}, called complete {leg['companion_called_complete']}",
          ev['exports']['legacy_in_companion_slot']['entries'] == 23 and leg['change_log']['total'] == 17 and
          not leg['companion_called_complete'], 'superseded',
          "If L26-01 is accepted: 'The first exporter took the count of 23 from another file and labelled the second "
          "copy complete. The revised exporter derives each count from the directory it checks; for two legacy "
          "copies it reports 17 entries and a failed companion role.' The next sentence can cite the L26-06 report "
          "(python3 -B -m experiments.claude_l26_06_report --check), which records both inputs, their roles and "
          "exits.")
    for x in S:
        assert x['verdict'] == 'supported' or x['recommendation'], x['statement']

    OUT.mkdir(parents=True, exist_ok=True)
    cols = ['line', 'paragraph', 'statement', 'numbers', 'denominator', 'source', 'recomputed', 'verdict',
            'recommendation']
    with (OUT / 'claims.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, cols, lineterminator='\n')
        w.writeheader()
        w.writerows(S)
    (OUT / 'review.json').write_text(json.dumps(dict(
        task='L26-08', manuscript=dict(path=TEX[0], sha256=TEX[1], scope_lines=[start + 1, end],
                                       section='13.44 Which archived answers can we reproduce?',
                                       first_paragraph=START),
        inputs=PINS, verdicts=dict(Counter(x['verdict'] for x in S)), statements=S), indent=1, sort_keys=True,
        ensure_ascii=False) + '\n')
    for x in S:
        print(x['line'], x['verdict'], '|', x['statement'][:70])
    print(dict(Counter(x['verdict'] for x in S)))


if __name__ == '__main__':
    main()
