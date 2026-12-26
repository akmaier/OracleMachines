"""K26-04: input status and comparison eligibility derived from raw records, before any I26-07 flag is read.
Phase 1 (derivation; an audit hook asserts that no file of experiments/results/i26-07-corrected-tables is opened):
  inputs     the 312 checked originals (U24-08) and the 12 AS9 inputs (I26-01 census, T19-15 rows by manifest entry);
             each checked original is timed when F25-08 names a selected call for it (215);
  pairs      the 60 explicit pairs, grouped from the raw rows of the eight logs (I26-04 raw_rows/check, imported
             unchanged); per side: result, clock (a printed clock on a completed row; an unfinished row records its
             outcome, and its printed 10.0 is a placeholder), load, checker cost on a certified side, exit record;
  selected   for each of the 215 selected calls, its comparator by the H26-07 rule from the raw rows: another arm on
             the same input in the same log section (paired if the pair index matches, otherwise unpaired), else
             comparator fields copied into the row (ag1, ag1_cpu, ag1_route, r19_08, t19_24), else missing;
  eligible   the H26-07 requirement: a comparator in the same run (explicit pair) and, on both sides, result, clock
             or unfinished outcome, load, checker cost on a certified side, and an exit record.
Every missing requirement is listed per pair and per selected call, so overlaps are visible; a disjoint split assigns
each exclusion to its first missing requirement in the order above.
Phase 2 (comparison): the derived values are compared with the I26-07 coverage.csv flags (comparison,
comparison_qualifies, explicit_pairs, explicit_pairs_two_certified, explicit_pairs_qualifying) and tables.json
subtotals. Controls on in-memory copies of the raw rows show that the derivation can return a qualifying pair (exits
added to both sides) and that each single requirement excludes it; a copy of the I26-07 table with a true flag changes
nothing in the derivation and is reported as a disagreement.
Outputs: experiments/results/k26-04-eligibility/{pairs.csv, selected.csv, summary.json, controls.json}
Run from the repository root: python3 -B -m experiments.claude_k26_04_eligibility
Written by Opus (Claude Opus 5.5) for todo.md task K26-04.
"""
from collections import Counter
import copy
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys

R = Path('experiments/results')
TABLES = R / 'i26-07-corrected-tables'
OUT = R / 'k26-04-eligibility'
MODULES = {'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
PINS = {'u24-08-archive-table/archive_table.json': 'f3596690daa79fec1e43dad892aa0b20850a860057a3a6ca8f0e7b952a3c7df4',
        'as9-futoshiki-large/manifest.json': '8c7fad959daff0cc5cdc9534dc85440375d2e6e3c7935555da7bbf252acb20a7',
        'q24-08-archive-reconcile/reconcile.json': '2968c6727705dd64caef40d82dddebfcda165235749ccb28db3dc20f1b2aae6c',
        'i26-01-log-sections/positions.csv': 'fdb35a9c043ba67e54006d2abbcf119df68e394b09a006280687556a7cd6b9b0',
        'f25-08-companion/companion.csv': '1f4c207368c9c15e6da95316fc72e47182a79d16c8304993a1b8c3a7b3276cb4'}
TABLE_PINS = {'coverage.csv': 'f06bbfccdc6cc972cf0cd9679787674f3122c5bebf4d939cd999b7c54dfddb69',
              'tables.json': 'fe2a8ce20f2e55cf1d0232638d276821ad95555064e313d8aada92f372f30b7f'}
REQS = ('same-run comparator', 'result', 'clock or unfinished outcome', 'load', 'checker on certified', 'exit')
COPIED = ('ag1', 'ag1_cpu', 'ag1_route', 'r19_08', 't19_24')
UNFINISHED = ('timeout', 'deadline')
KINDS = {'paired': 'paired, same run', 'unpaired': 'other arm, same log (unpaired)',
         'copied': 'copied into the row (other run)', 'missing': 'missing'}

OPENED = []
GUARD = [False]


def hook(event, args):
    if GUARD[0] and event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.path.abspath(os.fsdecode(args[0]))
        if p.startswith(os.path.abspath(TABLES) + os.sep):
            OPENED.append(p)


sys.addaudithook(hook)


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return b


def side_missing(raw, cls):
    """Requirements (other than the pairing) a single observation does not record."""
    miss = []
    if raw.get('result') is None:
        miss.append('result')
    clock = raw.get('worker_cpu', raw.get('cpu'))
    if cls not in UNFINISHED and clock is None:
        miss.append('clock or unfinished outcome')
    if raw.get('load') is None:
        miss.append('load')
    if raw.get('result') == 'certified' and raw.get('checker_cpu') is None:
        miss.append('checker on certified')
    if raw.get('exit') is None:
        miss.append('exit')
    return miss


def derive(raw, positions, archive, as9, selected):
    """Pairs, selected calls and inputs from raw rows only."""
    from experiments import claude_i26_04_explicit_pairs as i4
    pairs, _, problems = i4.check(raw, positions)
    pair_rows = []
    for (log, section, digest, pair), rs, issues in sorted(pairs, key=lambda x: tuple(map(str, x[0]))):
        miss = sorted({m for r in rs for m in side_missing(raw[r['position']][0], r['cls'])}, key=REQS.index)
        if issues or len(rs) != 2:
            miss = ['same-run comparator'] + miss
        pair_rows.append(dict(
            log=log, section=section, digest=digest, pair=pair,
            population='checked' if digest in archive else 'AS9' if digest in as9 else 'other',
            original=archive[digest]['id'] if digest in archive else digest[:16],
            verdict=archive[digest]['verdict'] if digest in archive else '',
            sides=' | '.join(f"{r['position']} {r['arm']} {r['cls']}" for r in rs),
            outcome=' / '.join(sorted(r['cls'] for r in rs)),
            both_completed=all(r['cls'] not in UNFINISHED for r in rs),
            missing=';'.join(miss), eligible=not miss))
    in_pair = {r['position']: (k, rs) for k, rs, _ in pairs for r in rs}

    sel_rows = []
    for src, at in sorted(selected.items(), key=lambda x: archive[x[0]]['id']):
        p, call = positions[at], raw[at][0]
        others = [q for q, pp in positions.items() if q != at and (pp['log'], pp['section'], pp['digest']) ==
                  (p['log'], p['section'], p['digest']) and raw[q][0].get('arm') != call.get('arm')]
        comp = None
        if others and 'pair' in call:
            same = [q for q in others if raw[q][0].get('pair') == call['pair']]
            kind, comp = ('paired', same[0]) if len(same) == 1 else ('unpaired', None)
        elif others:
            kind = 'unpaired'
        elif any(f in call for f in COPIED):
            kind = 'copied'
        else:
            kind = 'missing'
        miss = [] if kind == 'paired' else ['same-run comparator']
        miss += side_missing(call, p['cls'])
        if comp:
            miss += side_missing(raw[comp][0], positions[comp]['cls'])
        miss = sorted(set(miss), key=REQS.index)
        sel_rows.append(dict(
            id=archive[src]['id'], verdict=archive[src]['verdict'], selected=at, selected_class=p['cls'],
            comparator_kind=kind, comparator=comp or '', comparator_class=positions[comp]['cls'] if comp else '',
            candidates=len(others), in_explicit_pair=at in in_pair, missing=';'.join(miss), eligible=not miss))

    inputs = dict(
        checked=dict(total=len(archive), **Counter(a['verdict'] for a in archive.values())),
        timed=dict(total=len(selected), **Counter(archive[s]['verdict'] for s in selected)),
        not_timed=dict(total=len(archive) - len(selected),
                       **Counter(a['verdict'] for s, a in archive.items() if s not in selected)),
        as9=dict(total=len(as9), with_pairs=len({r['digest'] for r in pair_rows if r['population'] == 'AS9'})))
    return pair_rows, sel_rows, inputs, problems


def exclusions(rows):
    """Overlapping counts per requirement, the exact combinations, and a disjoint split by first missing."""
    miss = [r['missing'].split(';') if r['missing'] else [] for r in rows]
    return dict(rows=len(rows), eligible=sum(not m for m in miss),
                by_requirement_overlapping={q: sum(q in m for m in miss) for q in REQS},
                combinations=dict(sorted(Counter(' + '.join(m) or '(none)' for m in miss).items())),
                disjoint_first_missing={q: sum(bool(m) and m[0] == q for m in miss) for q in REQS})


def load_inputs():
    for m, h in MODULES.items():
        assert sha256(Path(m).read_bytes()).hexdigest() == h, m
    from experiments import claude_i26_01_log_sections as i1
    from experiments import claude_i26_04_explicit_pairs as i4
    archive = {a['source']: a for a in json.loads(pinned('u24-08-archive-table/archive_table.json'))['rows']}
    manifest = json.loads(pinned('as9-futoshiki-large/manifest.json'))
    census_rows = json.loads(pinned('q24-08-archive-reconcile/reconcile.json'))['rows']
    logs = {log: i1.history(log)[0] for log in i1.LOGS}
    pos, errors = i1.census(logs, census_rows, {a['id']: h for h, a in archive.items()}, manifest)
    assert not errors and len(pos) == 480
    positions = {p['position']: p for p in csv.DictReader(io.StringIO(pinned('i26-01-log-sections/positions.csv')
                                                                      .decode()))}
    assert set(positions) == set(pos) and all(positions[a]['cls'] == pos[a]['cls'] and
                                              positions[a]['digest'] == pos[a]['digest'] for a in pos)
    raw = i4.raw_rows(logs)
    selected = {r['source']: r['position'] for r in csv.DictReader(io.StringIO(
        pinned('f25-08-companion/companion.csv').decode()))}
    as9 = {pos[a]['digest'] for a in pos if pos[a]['digest'] not in archive}
    assert as9 <= {m['sha256'] for m in manifest}
    return raw, positions, archive, as9, selected


def compare(sel_rows, pair_rows, d=TABLES):
    """Phase 2: derived values against the I26-07 flags in table directory d."""
    cov = {r['id']: r for r in csv.DictReader(io.StringIO((d / 'coverage.csv').read_text()))}
    sub = json.loads((d / 'tables.json').read_text())['subtotals']
    diffs = []
    by_id = {r['id']: r for r in sel_rows}
    on = [p for p in pair_rows if p['population'] == 'checked']
    per = Counter(p['original'] for p in on)
    two = Counter(p['original'] for p in on if p['both_completed'])
    qual = Counter(p['original'] for p in on if p['eligible'])
    for i, c in sorted(cov.items()):
        s = by_id.get(i)
        want = dict(comparison=KINDS[s['comparator_kind']] if s else 'not applicable (no timing call)',
                    comparison_qualifies=str(bool(s and s['eligible'])), explicit_pairs=str(per[i]),
                    explicit_pairs_two_certified=str(two[i]), explicit_pairs_qualifying=str(qual[i]))
        for f, v in want.items():
            if c[f] != v:
                diffs.append(f'coverage.csv {i} {f}: table {c[f]!r}; derived {v!r}')
    want = dict(comparison_qualifies=sum(s['eligible'] for s in sel_rows), explicit_pairs_on_312=len(on),
                explicit_pairs_qualifying=sum(p['eligible'] for p in on))
    for f, v in want.items():
        if sub.get(f) != v:
            diffs.append(f'tables.json subtotals {f}: table {sub.get(f)!r}; derived {v!r}')
    return diffs


def main():
    import shutil
    import tempfile
    GUARD[0] = True
    raw, positions, archive, as9, selected = load_inputs()
    pair_rows, sel_rows, inputs, problems = derive(raw, positions, archive, as9, selected)
    GUARD[0] = False
    assert not OPENED, OPENED
    assert not problems and len(pair_rows) == 60 and len(sel_rows) == 215
    kinds = Counter(r['comparator_kind'] for r in sel_rows)
    assert kinds == {'paired': 3, 'unpaired': 9, 'copied': 4, 'missing': 199}, kinds

    for f, h in TABLE_PINS.items():
        assert sha256((TABLES / f).read_bytes()).hexdigest() == h, f
    diffs = compare(sel_rows, pair_rows)

    # Controls on in-memory copies of the raw rows (phase 1 only) and one copy of the table (phase 2).
    controls = []
    p0 = next(p for p in sel_rows if p['comparator_kind'] == 'paired')
    a, b = p0['selected'], p0['comparator']

    def ctrl(name, edit, want_sel, want_pair):
        c = copy.deepcopy(raw)
        edit(c)
        prs, sls, _, probs = derive(c, positions, archive, as9, selected)
        s = next(r for r in sls if r['id'] == p0['id'])
        pr = next(r for r in prs if a in r['sides'])
        got = (s['eligible'], s['missing'], pr['eligible'])
        assert (got[0], got[2]) == (want_sel, want_pair) and (want_sel or got[1]), (name, got, probs)
        controls.append(dict(case=name, selected_eligible=got[0], selected_missing=got[1], pair_eligible=got[2],
                             eligible_selected=sum(r['eligible'] for r in sls),
                             eligible_pairs=sum(r['eligible'] for r in prs)))

    def exits(*ats):
        return lambda c: [c[x][0].__setitem__('exit', 0) for x in ats]
    ctrl(f'{p0["id"]}: exit 0 added to both sides of its pair', exits(a, b), True, True)
    ctrl(f'{p0["id"]}: exit added to the selected side only', exits(a), False, False)
    ctrl(f'{p0["id"]}: exits on both sides, comparator load removed',
         lambda c: (exits(a, b)(c), c[b][0].__setitem__('load', None)), False, False)
    ctrl(f'{p0["id"]}: exits on both sides, selected checker cost removed',
         lambda c: (exits(a, b)(c), c[a][0].__setitem__('checker_cpu', None)), False, False)
    ctrl(f'{p0["id"]}: exits on both sides, selected result removed',
         lambda c: (exits(a, b)(c), c[a][0].__setitem__('result', None)), False, False)
    ctrl(f'{p0["id"]}: exits on both sides, comparator moved to pair 9 (unpaired)',
         lambda c: (exits(a, b)(c), c[b][0].__setitem__('pair', 9)), False, False)

    tmp = Path(tempfile.mkdtemp(prefix='k26-04-')).resolve()
    try:
        d = tmp / 'tables'
        shutil.copytree(TABLES, d)
        rows = list(csv.reader(io.StringIO((d / 'coverage.csv').read_text())))
        col = rows[0].index('comparison_qualifies')
        next(r for r in rows if r[0] == p0['id'])[col] = 'True'
        with (d / 'coverage.csv').open('w', newline='') as fh:
            csv.writer(fh, lineterminator='\n').writerows(rows)
        GUARD[0] = True
        _, sls, _, _ = derive(raw, positions, archive, as9, selected)
        GUARD[0] = False
        flag_diffs = compare(sls, pair_rows, d)
        assert sum(r['eligible'] for r in sls) == 0 and flag_diffs == [
            f"coverage.csv {p0['id']} comparison_qualifies: table 'True'; derived 'False'"], flag_diffs
        controls.append(dict(case=f'I26-07 copy with {p0["id"]} comparison_qualifies True', eligible_selected=0,
                             reported=flag_diffs))
    finally:
        shutil.rmtree(tmp)

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (('pairs.csv', pair_rows), ('selected.csv', sel_rows)):
        with (OUT / name).open('w', newline='') as fh:
            w = csv.DictWriter(fh, list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    on = [p for p in pair_rows if p['population'] == 'checked']
    off = [p for p in pair_rows if p['population'] == 'AS9']
    summary = dict(
        task='K26-04', modules=MODULES, inputs_pinned=PINS, i26_07_pins=TABLE_PINS,
        i26_07_opened_during_derivation=len(OPENED), requirements=list(REQS),
        inputs=inputs,
        selected=dict(comparator_kinds=dict(kinds), in_explicit_pair=sum(r['in_explicit_pair'] for r in sel_rows),
                      exclusions=exclusions(sel_rows),
                      by_kind={k: exclusions([r for r in sel_rows if r['comparator_kind'] == k]) for k in kinds}),
        pairs=dict(checked=dict(exclusions(on), outcomes=dict(Counter(p['outcome'] for p in on)),
                                originals=len({p['original'] for p in on})),
                   as9=dict(exclusions(off), outcomes=dict(Counter(p['outcome'] for p in off)),
                            inputs=len({p['digest'] for p in off}))),
        selected_vs_pairs=dict(selected_calls_in_a_pair=sorted(r['id'] for r in sel_rows if r['in_explicit_pair']),
                               checked_originals_with_pairs=sorted({p['original'] for p in on}),
                               pairs_without_a_selected_side=sum(not any(s['selected'] in p['sides']
                                                                         for s in sel_rows) for p in on)),
        i26_07_flags=dict(differences=diffs, agree=not diffs))
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(controls, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(inputs=inputs, selected=summary['selected']['exclusions'],
                          pairs_checked=summary['pairs']['checked'], pairs_as9=summary['pairs']['as9'],
                          vs=summary['selected_vs_pairs'], flags=diffs), indent=1))
    for c in controls:
        print(c['case'], '|', c.get('selected_missing', c.get('reported')))


if __name__ == '__main__':
    main()
