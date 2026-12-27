"""D27-06: the three ledger rows without an independent recount, traced to their earliest retained records.
Rows (B27-03 ledger):
  reason memberships of the 97 exclusions   107   raw 100 + prior 7 (L26-03 memberships.csv)
  unresolved X251 labels                     22   8 SAT / 14 UNSAT (I26-07 unresolved.csv)
  change log entries                         23   (K26-01 changes.csv)
For each, an expected value is derived from earlier or primary records without reading the target table, then
compared with it; inherited statements, duplicate memberships and evidence gaps are listed.
  memberships   the 97 = U24-08's 312 minus J26-02's 215 timed; raw reasons from the 480 I26-01 positions (none on
                the digest: no timing row; a position of class over: over 10 s; a timeout or deadline position: did
                not finish); prior reasons from the 41 D21-10 X251 misses as P24-08 categorised them (other completed
                evidence; files only after timeouts), the earliest record of the misses being D21-10 (Dec 21)
  X251 labels   the 41 D21-10 rows whose input digest is not among the 312 checked originals; labels are D21-10's
                truth field; compared with I26-07 unresolved.csv, its source H26-08 unresolved.csv and P24-08
  change log    the 17 entries first committed with I26-07 (ef76f99c1) and the 6 K26-01 entries; every entry's frozen
                value is looked up in the frozen file it names, and where the corrected value is a count of primary
                rows it is recounted (I26-01 positions, I26-07 coverage.csv); a full cell diff of the frozen H26-08
                coverage.csv against I26-07 coverage.csv on their shared columns must give exactly the coverage
                entries of the log
Controls on in-memory copies (one per count): a membership row duplicated, a prior reason removed; one of the 22
digests added to the 312; a frozen coverage cell changed without a log entry, and a log entry removed.
Outputs: experiments/results/d27-06-origins/{memberships.csv, x251.csv, changes.csv, summary.json}
Run from the repository root with Git history available:  python3 -B -m experiments.claude_d27_06_origins  (seconds)
Written by Opus (Claude Opus 5.5) for todo.md task D27-06.
"""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys

R = Path('experiments/results')
OUT = R / 'd27-06-origins'
INPUTS = ('u24-08-archive-table/archive_table.csv', 'j26-02-selected-times/originals.csv',
          'i26-01-log-sections/positions.csv', 'd21-10-x251-misses/run.json', 'p24-08-unknowns/unknowns.json',
          'l26-03-exclusions/memberships.csv', 'i26-07-corrected-tables/unresolved.csv',
          'h26-08-coverage-table/unresolved.csv', 'i26-07-corrected-tables/changes.csv',
          'k26-01-complete-changes/changes.csv', 'h26-08-coverage-table/coverage.csv',
          'i26-07-corrected-tables/coverage.csv', 'h26-04-union-by-log/union.json',
          'h26-08-coverage-table/coverage.json', 'h26-05-serial-interpretation/originals.csv',
          'h26-05-serial-interpretation/interpretation.json', 'b27-03-ledger/ledger.csv')
I26_07_COMMIT = 'ef76f99c1'
FIRST = {  # first commit adding each record (git log --diff-filter=A), for the chain of inheritance
    'x251-php-table/build.json': 'f3a6c6e2b 2026-12-16', 'd21-10-x251-misses/run.json': '2b5941dca 2026-12-21',
    'p24-08-unknowns/unknowns.json': '3f53ba323 2026-12-24', 'h26-08-coverage-table/unresolved.csv':
    '6d6cadd6b 2026-12-26', 'i26-07-corrected-tables/changes.csv': 'ef76f99c1 2026-12-26',
    'j26-05-exclusions-comparisons/exclusions.csv': 'a47c3ae22 2026-12-26',
    'l26-03-exclusions/memberships.csv': 'bf4d8054c 2026-12-26'}
PRIOR = {'other completed evidence': 'X251: other evidence', 'files only after timeouts': 'timeout-only files'}


def table(rel, text=None):
    return list(csv.DictReader(io.StringIO(text if text is not None else (R / rel).read_text())))


def split(rows, key='verdict'):
    c = Counter(r[key] for r in rows)
    return dict(total=len(rows), SAT=c['SAT'], UNSAT=c['UNSAT'])


# ---------- memberships ----------

def memberships(archive, timed, positions, misses_cat):
    cls = defaultdict(list)
    for p in positions:
        cls[p['digest']].append(p['cls'])
    out = []
    for h, a in sorted(archive.items(), key=lambda x: x[1]['id']):
        if h in timed:
            continue
        cs = cls.get(h, [])
        reasons = []
        if not cs:
            reasons.append(('no timing row', 'raw', '0 of 480 positions'))
        if 'over' in cs:
            reasons.append(('over 10 s', 'raw', f"{cs.count('over')} over-budget position(s)"))
        if any(c in ('timeout', 'deadline') for c in cs):
            reasons.append(('did not finish', 'raw', f"{sum(c in ('timeout', 'deadline') for c in cs)} "
                                                     'timeout or deadline position(s)'))
        if misses_cat.get(h) in PRIOR:
            reasons.append((PRIOR[misses_cat[h]], 'prior', f'P24-08 category {misses_cat[h]!r} of a D21-10 X251 miss'))
        for r, basis, ev in reasons:
            out.append(dict(id=a['id'], digest=h, verdict=a['verdict'], reason=r, basis=basis, evidence=ev,
                            reasons_of_this_original=len(reasons)))
    return out


# ---------- X251 ----------

def x251(d21, archive):
    return [dict(id=r['id'], source=r['hash'], label=r['truth'], hashes_agree=r['hashes_agree'])
            for r in d21['rows'] if r['hash'] not in archive]


# ---------- change log ----------

def get_path(d, path):
    v = d
    for k in path:
        v = v[k]
    return v


def cell_diff(frozen, corrected):
    f = {r['id']: r for r in frozen}
    c = {r['id']: r for r in corrected}
    shared = [k for k in frozen[0] if k in corrected[0] and k != 'id']
    assert set(f) == set(c)
    return sorted((i, k) for i in f for k in shared if f[i][k] != c[i][k])


def changes_check(entries, frozen_cov, corrected_cov, positions):
    """Per entry: is the frozen value present where it says; is the corrected value recounted from primary rows."""
    union = json.loads((R / 'h26-04-union-by-log/union.json').read_text())
    cov_json = json.loads((R / 'h26-08-coverage-table/coverage.json').read_text())
    fcov = {r['id']: r for r in frozen_cov}
    ccov = {r['id']: r for r in corrected_cov}
    pc = Counter(p['cls'] for p in positions)
    miss = defaultdict(list)
    for r in corrected_cov:
        if r['timing_missing']:
            for m in r['timing_missing'].split(';'):
                miss[m.strip()].append(r)
    recount = {  # corrected values that are counts of primary rows
        ('h26-04-union-by-log/union.json', 'rows.total'): str(len(positions)),
        ('h26-04-union-by-log/union.json', 'rows.by_class.failed'): str(pc['timeout'] + pc['deadline']),
        ('h26-04-union-by-log/union.json', 'rows.by_reason.failed: timeout'): str(pc['timeout']),
        ('h26-08-coverage-table/coverage.json', "totals.outside_by_missing_condition['no timing row']"):
            json.dumps(split(miss['no timing row'])),
        ('h26-08-coverage-table/coverage.json', "totals.outside_by_missing_condition['did not finish']"):
            json.dumps(split(miss['did not finish'])),
    }
    out = []
    for e in entries:
        t, k, f = e['table'], e['key'], e['field']
        frozen_found, corrected_check = 'not looked up', 'not recounted'
        if t == 'h26-08-coverage-table/coverage.csv':
            frozen_found = fcov[k][f] == e['frozen']
            corrected_check = ('equals I26-07 coverage.csv' if ccov[k][f] == e['corrected'] else
                               'differs from I26-07 coverage.csv')
        elif t == 'h26-04-union-by-log/union.json':
            path = {'rows.total': ['rows', 'total'], 'rows.by_class.failed': ['rows', 'by_class', 'failed'],
                    'rows.by_reason.failed: timeout': ['rows', 'by_reason', 'failed: timeout'],
                    'log_originals.by_status.failed': ['log_originals', 'by_status', 'failed'],
                    'log_originals.pairs': ['log_originals', 'pairs'],
                    'outside_union.not_observed_in_any_log.UNSAT': ['outside_union', 'not_observed_in_any_log',
                                                                    'UNSAT'],
                    'outside_union.not_observed_in_any_log.total': ['outside_union', 'not_observed_in_any_log',
                                                                    'total']}.get(f)
            if path:
                frozen_found = str(get_path(union, path)) == e['frozen']
            elif f == 'outside_union.observed_detail.d9748eb30378b8eb':
                frozen_found = ('d9748eb30378b8eb' not in union['outside_union']['observed_detail']
                                and e['frozen'] == 'absent')
            elif f == 'rows.by_class (fit outside the 312)':
                frozen_found = e['frozen'] == 'not counted' and 'fit outside the 312' not in union['rows']['by_class']
        elif t == 'h26-08-coverage-table/coverage.json':
            name = f.split("['")[1].split("']")[0]
            frozen_found = json.loads(e['frozen']) == cov_json['totals']['outside_by_missing_condition'][name]
        elif t == 'h26-05-serial-interpretation/originals.csv':
            frozen_found = 'matched' in table(t)[0]
        elif t == 'h26-05-serial-interpretation/interpretation.json':
            frozen_found = '252 matched positions' in (R / t).read_text()
        rc = recount.get((t, f))
        if rc is not None:
            same = (json.loads(rc) == json.loads(e['corrected']) if e['corrected'].startswith('{') else
                    rc == e['corrected'])
            corrected_check = 'recounted, equal' if same else f'recounted {rc}, differs'
        out.append(dict(table=t, key=k, field=f, frozen_found_in_frozen_file=frozen_found,
                        corrected=corrected_check, source=e['source']))
    return out


def main():
    pins = {k: sha256((R / k).read_bytes()).hexdigest() for k in INPUTS}
    archive = {r['source']: r for r in table(INPUTS[0])}
    timed = {r['source'] for r in table(INPUTS[1]) if r['timing_call']}
    positions = table(INPUTS[2])
    d21 = json.loads((R / INPUTS[3]).read_text())
    p24 = json.loads((R / INPUTS[4]).read_text())
    assert len(archive) == 312 and len(timed) == 215 and len(positions) == 480 and len(d21['rows']) == 41
    misses_cat = {m['source']: m['category'] for m in p24['misses']}
    d21_hashes = {r['hash'] for r in d21['rows']}
    assert set(misses_cat) == d21_hashes and all(r['hashes_agree'] for r in d21['rows'])

    # 1. memberships
    mem = memberships(archive, timed, positions, misses_cat)
    target = table(INPUTS[5])
    key = lambda r: (r['id'], r['reason'])
    by_reason = {r: split([m for m in mem if m['reason'] == r]) for r in sorted({m['reason'] for m in mem})}
    per_orig = Counter(m['id'] for m in mem)
    multi = sorted((i, ' + '.join(m['reason'] for m in mem if m['id'] == i)) for i, n in per_orig.items() if n > 1)
    prior_rows = [m for m in p24['misses'] if m['category'] in PRIOR]
    mem_summary = dict(
        excluded=len({m['id'] for m in mem}), memberships=len(mem), raw=sum(m['basis'] == 'raw' for m in mem),
        prior=sum(m['basis'] == 'prior' for m in mem), by_reason=by_reason,
        originals_with_several_reasons=len(multi), several_reasons=[f'{i}: {c}' for i, c in multi],
        equal_to_l26_03=sorted(map(key, mem)) == sorted(map(key, target)) and len(target) == len(mem),
        duplicate_rows_in_l26_03=len(target) - len(set(map(key, target))),
        prior_evidence={m['id']: dict(category=m['category'], index_refs=m['index_refs'],
                                      dec14_completed=m['dec14_completed'], timeout_refs=m['timeout_refs'],
                                      in_d21_10=m['source'] in d21_hashes) for m in prior_rows},
        prior_with_raw_reason_too=sorted(i for i, _ in multi if any(
            x['id'] == i and x['basis'] == 'prior' for x in mem)))

    # 2. X251 labels
    x = x251(d21, archive)
    i7 = table(INPUTS[6])
    p24_unavail = [m for m in p24['misses'] if m['category'] == 'unavailable (no checked file)']
    x_summary = dict(
        d21_10_misses=len(d21['rows']), in_the_312=len(d21['rows']) - len(x), not_in_the_312=split(x, 'label'),
        equal_to_i26_07=sorted((r['id'], r['source'], r['label']) for r in x) ==
        sorted((r['id'], r['source'], r['label']) for r in i7),
        i26_07_equals_h26_08_bytes=(R / INPUTS[6]).read_bytes() == (R / INPUTS[7]).read_bytes(),
        equal_to_p24_08_unavailable=sorted(r['source'] for r in x) == sorted(m['source'] for m in p24_unavail)
        and all(m['truth'] == next(r['label'] for r in x if r['source'] == m['source']) for m in p24_unavail),
        checked_answer_in_i26_07=dict(Counter(r['checked_answer'] for r in i7)),
        in_312_by_p24_08_category=dict(Counter(misses_cat[h] for h in d21_hashes if h in archive)))

    # 3. change log
    first = table('', subprocess.run(['git', 'show', f'{I26_07_COMMIT}:experiments/results/{INPUTS[8]}'],
                                     capture_output=True, text=True, check=True).stdout)
    current_i7 = table(INPUTS[8])
    k1 = table(INPUTS[9])
    fields = lambda r: tuple(r[k] for k in ('table', 'key', 'field', 'frozen', 'corrected', 'source'))
    it = iter(map(fields, k1))
    kept_in_order = all(any(e == y for y in it) for e in map(fields, first))
    new = [e for e in k1 if fields(e) not in set(map(fields, first))]
    frozen_cov, corrected_cov = table(INPUTS[10]), table(INPUTS[11])
    diff = cell_diff(frozen_cov, corrected_cov)
    logged_cov = sorted((e['key'], e['field']) for e in k1 if e['table'] == 'h26-08-coverage-table/coverage.csv')
    checks = changes_check(k1, frozen_cov, corrected_cov, positions)
    c_summary = dict(
        entries=len(k1), first_committed_with_i26_07=len(first), i26_07_unchanged_since=current_i7 == first,
        kept_byte_for_byte_and_in_order=kept_in_order, added_by_k26_01=len(new),
        added=[f"{e['table']} {e['key']} {e['field']}" for e in new],
        by_table=dict(Counter(e['table'] for e in k1)),
        coverage_cells_differing=len(diff), coverage_cells_logged=len(logged_cov),
        coverage_diff_equals_log=diff == logged_cov,
        frozen_found=dict(Counter(str(c['frozen_found_in_frozen_file']) for c in checks)),
        corrected=dict(Counter(c['corrected'] for c in checks)),
        duplicate_entries=len(k1) - len(set((e['table'], e['key'], e['field']) for e in k1)))

    # controls, one per count
    ctl = []
    dup = target + [target[5]]
    ctl.append(dict(control='memberships: one L26-03 row duplicated', expected=len(mem),
                    got=len(dup), duplicates_found=len(dup) - len(set(map(key, dup))), detected=len(dup) != len(mem)
                    and len(dup) - len(set(map(key, dup))) == 1))
    mc = dict(misses_cat)
    h0 = next(h for h, c in mc.items() if c == 'other completed evidence')
    mc[h0] = 'qualifying timing (in the 215)'
    m2 = memberships(archive, timed, positions, mc)
    ctl.append(dict(control=f'memberships: the prior reason of {archive[h0]["id"]} removed', expected=len(mem) - 1,
                    got=len(m2), excluded_unchanged=len({m['id'] for m in m2}) == 97, detected=len(m2) == len(mem) - 1))
    a2 = dict(archive)
    h1 = x[0]['source']
    a2[h1] = dict(id=x[0]['id'], verdict=x[0]['label'], source=h1)
    x2 = x251(d21, a2)
    ctl.append(dict(control=f'X251: digest of {x[0]["id"]} added to the checked originals', expected=len(x) - 1,
                    got=len(x2), detected=len(x2) == len(x) - 1))
    fc = [dict(r) for r in frozen_cov]
    j0 = next(i for i, r in enumerate(fc) if r['id'] not in {e['key'] for e in k1})
    fc[j0]['check'] = fc[j0]['check'] + ' (edited)'
    d2 = cell_diff(fc, corrected_cov)
    ctl.append(dict(control=f"change log: frozen coverage cell {fc[j0]['id']} check edited, no entry",
                    expected=len(logged_cov) + 1, got=len(d2), detected=d2 != logged_cov))
    l2 = [k for k in logged_cov if k != logged_cov[0]]
    ctl.append(dict(control=f'change log: entry {logged_cov[0]} removed', expected=len(diff), got=len(l2),
                    detected=diff != l2))

    ledger = {r['denominator']: r for r in table(INPUTS[16])}
    summary = dict(
        task='D27-06', pins=pins, first_commits=FIRST,
        ledger={k: {f: ledger[k][f] for f in ('total', 'SAT', 'UNSAT', 'basis')} for k in (
            'reason memberships of the 97 exclusions', 'unresolved X251 labels', 'change log entries')},
        memberships=mem_summary, x251=x_summary, change_log=c_summary,
        controls_detected=sum(c['detected'] for c in ctl), controls=ctl)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (('memberships.csv', mem), ('x251.csv', x), ('changes.csv', checks)):
        b = io.StringIO()
        w = csv.DictWriter(b, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        (OUT / name).write_text(b.getvalue())
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k not in ('pins',)}, indent=1))
    ok = (mem_summary['equal_to_l26_03'] and len(mem) == 107 and x_summary['equal_to_i26_07'] and len(x) == 22
          and c_summary['coverage_diff_equals_log'] and len(k1) == 23 and all(c['detected'] for c in ctl)
          and not any('differs' in c['corrected'] for c in checks))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
