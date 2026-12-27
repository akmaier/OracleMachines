"""B27-03: a corrected claim ledger for the exit and provenance language of A27-08.
Starts from A27-08's 18 denominators (ledger(), imported unchanged and pinned) and corrects or adds:
  exits      all 38 exit records reconciled by return code, signal, final event, digest binding and receipt
             (I26-02 relation, defined only for the 282 in-budget positions on checked originals): the seven clean
             exits overall (return code 0, no signal) are split into the five on in-budget calls on checked originals
             and the two on over-budget calls; a final event marked certified is not a clean exit (two SIGXCPU kills
             carry one).
  union      the selected (215), serial (16) and paired (120 sides) positions are first united by position identity,
             with every overlap, and only then are their exit records counted.
  provenance the 97 exclusions and their 107 reason memberships name every prior record they depend on (path, sha256,
             what it supplies), reason by reason; membership in the 97 is recomputed from the raw rows (no in-budget
             position) and must equal the prior selection (no F25-08 recorded call).
Unsupported claims are restated accordingly.
Outputs: experiments/results/b27-03-ledger/{ledger.csv, ledger.json, exits.csv}
Run from the repository root with Git history available: python3 -B -m experiments.claude_b27_03_ledger
Written by Opus (Claude Opus 5.5) for todo.md task B27-03.
"""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

MODULES = {'experiments/claude_a27_08_ledger.py': '09d880fe82aaab3cd6baed1cceae00b288bdc04d1ef61cbfbce3e456689beff5',
           'experiments/claude_j26_05_exclusions_comparisons.py':
           '32a0cdfcd90c37f48f3b7cd2ffec1b45b109ea420472c6f2523a81eb00d4cc3b',
           'experiments/claude_i26_01_log_sections.py':
           '1c57e3e4c6d2572f65a9a7b6498fb17cdfcaa8394779e85cb3fc085eb58eb9a8'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_a27_08_ledger as a8  # noqa: E402

R = Path('experiments/results')
OUT = R / 'b27-03-ledger'
NOT_282 = 'none (outside the 282: I26-02 relates in-budget positions on checked originals only)'
# what each prior record supplies to the 97 exclusions and their reason memberships (J26-05 reference())
PRIOR_97 = {
    'u24-08-archive-table/archive_table.json': 'the 312 checked originals with verdicts; the timeout_only flag '
                                               "(reason 'timeout-only files')",
    'q24-08-archive-reconcile/reconcile.json': 'the reference rows of the I26-01 census (log rows to digests)',
    'as9-futoshiki-large/manifest.json': 'AS9 digests, kept out of the census of checked originals',
    'f25-08-companion/companion.csv': 'the recorded (selected) call per original: an exclusion is an original with '
                                      'none (here checked against the raw rule: no in-budget position)',
    'p24-08-unknowns/unknowns.json': "P24-08 category 'other completed evidence' (reason 'X251: other evidence')",
}
REASON_BASIS = {
    'no timing row': ('raw', 'no position on the digest among the 480 rows of the eight history-pinned logs',
                      ['u24-08-archive-table/archive_table.json', 'q24-08-archive-reconcile/reconcile.json',
                       'as9-futoshiki-large/manifest.json']),
    'over 10 s': ('raw', "a completed position with clock + checker of 10 s or more (cls 'over')",
                  ['u24-08-archive-table/archive_table.json', 'q24-08-archive-reconcile/reconcile.json',
                   'as9-futoshiki-large/manifest.json']),
    'did not finish': ('raw', 'a timeout or deadline position (printed 10.0 is a placeholder)',
                       ['u24-08-archive-table/archive_table.json', 'q24-08-archive-reconcile/reconcile.json',
                        'as9-futoshiki-large/manifest.json']),
    'timeout-only files': ('prior', 'U24-08 timeout_only flag, not recomputed',
                           ['u24-08-archive-table/archive_table.json']),
    'X251: other evidence': ('prior', "P24-08 category 'other completed evidence', not recomputed",
                             ['p24-08-unknowns/unknowns.json']),
}


def file_sha(p):
    return sha256((R / p).read_bytes()).hexdigest()


def build():
    from experiments import claude_a27_05_exits as a5
    from experiments import claude_i26_01_log_sections as i1
    from experiments import claude_i26_04_explicit_pairs as i4
    from experiments import claude_j26_05_exclusions_comparisons as j5
    from experiments import claude_k26_04_eligibility as k4
    from experiments import claude_l26_02_categories as l2
    from experiments import claude_l26_03_exclusions as l3
    base = a8.ledger()
    assert len(base) == 18
    raw, positions, archive, as9, sel = k4.load_inputs()
    ref, _ = l2.reference()
    _, _, ex, _ = l3.reference()
    pairs, _, problems = i4.check(raw, positions)
    assert not problems
    relation = {r['position']: r['relation'] for r in csv.DictReader(
        a8.pinned('i26-02-verified-vs-selected/positions.csv').decode().splitlines())}
    selected = set(sel.values())
    serial = {o['call'] for o in ref.values() if o['call'] and o['mode'] == 'serial'}
    sides = {r['position'] for _, rs, _ in pairs for r in rs}
    exits, fit, unmatched, _ = a5.census(raw, positions, archive, selected, serial, sides, relation)
    assert len(exits) == 38 and len(fit) == 282 and len(unmatched) == 30

    # 1. the 38 exit records, reconciled
    fit_s, um_s = set(fit), set(unmatched)
    union = selected | serial | sides
    xrows = []
    for r in sorted(exits, key=lambda r: (r['log'], r['position'])):
        at = r['position']
        state = ('clean' if r['clean'] else
                 'killed after a final certified event' if r['final'] == 'certified' else 'killed, no final event')
        xrows.append(dict(
            position=at, id=r['id'], verdict=r['verdict'], cls=r['cls'], returncode=r['returncode'],
            signal=r['signal'] if r['signal'] is not None else '', final_event=r['final'] or '',
            answer=r['answer'] if r['answer'] is not None else '', digest_bound=r['event_sha256'] == r['digest'],
            state=state, bound=r['bound'], in_budget_checked=at in fit_s,
            receipt=relation[at] if at in fit_s else NOT_282, selected=at in selected, serial=at in serial,
            pair_side=at in sides, in_union=at in union, why=r['why']))
    st = Counter(x['state'] for x in xrows)
    clean = [x for x in xrows if x['state'] == 'clean']
    clean_fit = [x for x in clean if x['in_budget_checked']]
    clean_other = [x for x in clean if not x['in_budget_checked']]
    kill_cert = [x for x in xrows if x['state'] == 'killed after a final certified event']
    assert (len(clean), len(clean_fit), len(clean_other), len(kill_cert), st['killed, no final event']) == \
        (7, 5, 2, 2, 29)
    assert all(x['bound'] for x in clean) and not any(x['bound'] for x in xrows if x['state'] != 'clean')
    assert all(x['position'] in um_s for x in clean_fit)
    cert_final = sum(x['final_event'] == 'certified' for x in xrows)
    um_orig = Counter(raw_id for raw_id in (archive[positions[a]['digest']]['id'] for a in unmatched))

    # 2. the union of selected, serial and paired positions, by identity
    ov = dict(selected=len(selected), serial=len(serial), pair_sides=len(sides),
              serial_within_selected=len(serial & selected), pair_sides_within_selected=len(sides & selected),
              serial_and_pair_sides=len(serial & sides), union=len(union),
              union_on_checked=sum(positions[a]['digest'] in archive for a in union),
              union_on_as9=sum(positions[a]['digest'] in as9 for a in union))
    ux = [x for x in xrows if x['in_union']]

    # 3. provenance of the 97 and the 107
    for p in PRIOR_97:
        assert file_sha(p) == j5.PINS[p], p
    no_fit = {h for h in archive if not any(positions[a]['digest'] == h and positions[a]['cls'] == 'fit'
                                            for a in positions)}
    no_f25 = set(archive) - set(sel)
    assert no_fit == no_f25 == set(ex) and len(ex) == 97
    memb = Counter(x for t in ex.values() for x in t['reasons'])
    assert sum(memb.values()) == 107 and set(memb) == set(REASON_BASIS)
    vsplit = {k: a8.split([dict(verdict=t['verdict']) for t in ex.values() if k in t['reasons']]) for k in memb}
    prior = [dict(path=f'{R}/{p}', sha256=j5.PINS[p], supplies=s) for p, s in PRIOR_97.items()]
    logs = {f'{R}/{lg}': h for lg, h in i1.LOGS.items()}
    reasons = [dict(reason=k, memberships=memb[k], **vsplit[k], basis=REASON_BASIS[k][0], rule=REASON_BASIS[k][1],
                    prior=[f'{R}/{p}' for p in REASON_BASIS[k][2]]) for k in REASON_BASIS]
    n_raw = sum(memb[k] for k in REASON_BASIS if REASON_BASIS[k][0] == 'raw')

    # 4. the ledger
    by = {r['denominator']: dict(r) for r in base}
    out = []

    def keep(name, **edit):
        r = by.pop(name)
        r.update(edit)
        out.append(r)

    def add(**r):
        out.append(dict(dict(SAT='', UNSAT=''), **r))

    keep('positions in the eight timing logs')
    keep('positions on checked originals')
    keep('in-budget (fit) positions on checked originals')
    keep('checked originals')
    keep('checked originals with a qualifying in-budget call')
    keep('checked originals without a qualifying time', basis='raw + prior',
         detail=f"membership raw: no in-budget position among the 480 (equal to the 97 originals without an F25-08 "
                f"recorded call); the 312 and their verdicts are prior (U24-08); {sum(memb.values())} reason "
                'memberships, see the next row',
         evidence='J26-05 reference via L26-03 reference(); prior: ' + ', '.join(PRIOR_97))
    add(denominator='reason memberships of the 97 exclusions', total=sum(memb.values()), basis='raw + prior',
        detail='; '.join(f"{k} {memb[k]} ({vsplit[k]['SAT']} / {vsplit[k]['UNSAT']}, {REASON_BASIS[k][0]})"
                         for k in REASON_BASIS) + f'; raw {n_raw}, prior {sum(memb.values()) - n_raw}',
        evidence='J26-05 reference via L26-03 reference(); prior: U24-08 timeout_only, P24-08 categories')
    keep('timed originals by checker reading')
    keep('over-budget positions on checked originals')
    keep('comparisons of the selected calls')
    keep('explicit pairs')
    add(denominator='selected, serial and paired positions, united by identity', total=ov['union'], basis='raw',
        detail=f"selected {ov['selected']}, serial {ov['serial']} (all within the selected: "
               f"{ov['serial_within_selected']}), pair sides {ov['pair_sides']} (within the selected "
               f"{ov['pair_sides_within_selected']}); on checked originals {ov['union_on_checked']}, AS9 "
               f"{ov['union_on_as9']}",
        evidence='K26-04 load_inputs (F25-08 selection), L26-02 reference (mode), I26-04 check (pairs)')
    by.pop('exit records on the selected, serial and paired calls')
    add(denominator='exit records on the united selected, serial and paired positions', total=len(ux), basis='raw',
        detail=f"0 of {ov['union']} positions has an exit record", evidence='A27-05 census')
    keep('exit records in the eight logs',
         detail=f"clean (return code 0, no signal) {len(clean)}; killed by signal 24 (return code -24) "
                f"{st['killed after a final certified event'] + st['killed, no final event']}: "
                f"{st['killed after a final certified event']} after a final certified event, "
                f"{st['killed, no final event']} with no final event; final event certified {cert_final} "
                f"(= {len(clean)} clean + {len(kill_cert)} killed)")
    add(denominator='clean exits in the eight logs', total=len(clean), **a8.split(clean), basis='raw',
        detail=f"return code 0, no signal, final event certified on the row's digest, answer = verdict; in-budget "
               f"on checked originals {len(clean_fit)}, over budget {len(clean_other)} "
               f"({', '.join(sorted(x['id'] for x in clean_other))})", evidence='A27-05 census')
    keep('clean exits bound to their rows among the in-budget checked positions',
         denominator='clean exits on in-budget calls on checked originals',
         detail=f"{len(clean_fit)} of the {len(clean)} clean exits; each on one of the 30 positions without a "
                f"verified receipt (I26-02 'no verified record'), one per original: "
                f"{', '.join(sorted(x['id'] for x in clean_fit))}")
    add(denominator='exits killed by signal 24 after a final certified event', total=len(kill_cert),
        **a8.split(kill_cert), basis='raw',
        detail=f"return code -24 with a final event marked certified, over budget, on "
               f"{', '.join(sorted(x['id'] for x in kill_cert))}; counting the final event as a clean termination "
               f"would give {cert_final} instead of {len(clean)}", evidence='A27-05 census')
    keep('in-budget checked positions without a verified receipt',
         detail=f"of {len(fit)} (raw); receipt relation from I26-02 (accepted Dec 25); "
                f"{len(um_orig)} SAT originals with {sorted(set(um_orig.values()))[0]} calls each; "
                f"{len(clean_fit)} of the 30 carry a clean exit, one per original")
    keep('AS9 inputs outside the 312')
    keep('unresolved X251 labels')
    keep('change log entries')
    keep('input evidence classes of the checked originals')
    assert not by, by
    for r in out:
        r.setdefault('prior_dependencies', '')
    pd = {'checked originals without a qualifying time': list(PRIOR_97),
          'reason memberships of the 97 exclusions': ['u24-08-archive-table/archive_table.json',
                                                      'p24-08-unknowns/unknowns.json',
                                                      'q24-08-archive-reconcile/reconcile.json',
                                                      'as9-futoshiki-large/manifest.json']}
    for r in out:
        if r['denominator'] in pd:
            r['prior_dependencies'] = ' '.join(f'{R}/{p}@{j5.PINS[p][:12]}' for p in pd[r['denominator']])
    req = {r['denominator']: r['total'] for r in out}
    assert (req['checked originals with a qualifying in-budget call'],
            req['checked originals without a qualifying time'], req['reason memberships of the 97 exclusions'],
            req['in-budget checked positions without a verified receipt'], req['clean exits in the eight logs'],
            req['clean exits on in-budget calls on checked originals']) == (215, 97, 107, 30, 7, 5), req

    unsupported = [u for u in a8.UNSUPPORTED if not u[0].startswith('that any exit count other than the five')]
    unsupported = [(c, w.replace('the five clean exits', 'the five clean in-budget exits'))
                   for c, w in unsupported]
    unsupported = [((c.replace('the five clean exits', 'the five clean in-budget exits')), w) for c, w in unsupported]
    unsupported += [
        ('that the five are all the clean exits in the logs',
         f'there are {len(clean)} clean exits; {len(clean_other)} are on over-budget calls '
         f"({', '.join(sorted(x['id'] for x in clean_other))})"),
        ('that a final event marked certified shows a clean exit',
         f"{len(kill_cert)} records carry one and were killed by signal 24 (return code -24)"),
        ('that any selected, serial or paired position has a recorded exit',
         f"none of the {ov['union']} positions in their union has an exit record"),
        ('that the 97 exclusions and 107 memberships are recomputed from raw rows alone',
         f"the 312 and their verdicts are U24-08's; {sum(memb.values()) - n_raw} memberships "
         '(timeout-only files, X251 other evidence) are read from U24-08 and P24-08'),
    ]
    summary = dict(task='B27-03', modules=MODULES, a27_08_pins=a8.PINS, exits=dict(
        records=len(xrows), states=dict(st), clean_in_budget_checked=len(clean_fit), clean_over_budget=len(clean_other),
        final_event_certified=cert_final, receipts=dict(Counter(x['receipt'] for x in xrows))),
        union=ov, exclusions=dict(inputs=len(ex), **a8.split([dict(verdict=t['verdict']) for t in ex.values()]),
                                  memberships=sum(memb.values()), reasons=reasons,
                                  equal_raw_rule_and_prior_selection=True, prior_records=prior,
                                  raw_logs=logs),
        unsupported=[dict(claim=c, why=w) for c, w in unsupported])
    return out, xrows, summary


def main(argv=None):
    out, xrows, summary = build()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'ledger.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(out)
    with (OUT / 'exits.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(xrows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(xrows)
    basis = Counter(r['basis'] for r in out)
    (OUT / 'ledger.json').write_text(json.dumps(dict(summary, rows=out, basis=dict(basis)), indent=1,
                                                sort_keys=True, ensure_ascii=False, default=str) + '\n')
    for r in out:
        print(f"{r['total']:>4} {r['SAT']!s:>4} {r['UNSAT']!s:>4} {r['basis']:<12} {r['denominator']}")
    print(dict(basis))
    print(json.dumps(dict(exits=summary['exits'], union=summary['union']), indent=1, default=str))
    return 0


if __name__ == '__main__':
    sys.exit(main())
