"""A27-05: trace the five clean exit records among the 282 in-budget positions on checked inputs to their raw rows.
Raw rows come from the eight history-pinned logs (K26-04 load_inputs, which reads them through I26-01 / I26-04;
imported unchanged, pinned). A worker exit record is a row's `exit` field: returncode, signal, the number of events and
the final event (final, route, answer, sha256, cpu). An exit is
  clean  returncode 0 and no signal
  bound  the final event's sha256 equals the row's input digest (I26-01 position digest = U24-08 source), the event is
         final 'certified' and its answer matches the U24-08 verdict (True for SAT)
Recomputed from the raw rows: every exit record among the 480 positions; the exits among the 282 fit positions on
checked inputs, the 215 selected calls, the 16 serial selected calls and the 120 sides of the 60 explicit pairs; the
30 of the 282 without a verified receipt (I26-02 relation 'no verified record') and where the five fall.
Controls on in-memory copies of the raw rows: a substituted final event, swapped exit records, a changed return code,
a signal, a non-final event, a wrong answer, a removed record and a record moved onto a selected call.
Outputs: experiments/results/a27-05-exits/{exits.csv, unmatched.csv, summary.json, controls.json}
Run from the repository root with Git history available: python3 -B -m experiments.claude_a27_05_exits
Written by Opus (Claude Opus 5.5) for todo.md task A27-05.
"""
from collections import Counter
import copy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

MODULES = {'experiments/claude_k26_04_eligibility.py': 'a4d9f7706d1d93a9f86aaa5847859e2fb6b2614544e94083de879106ee17a0e7',
           'experiments/claude_i26_04_explicit_pairs.py':
           'd8a3c81f80b965281817c48aa435c8b2241b3ae1d60832908650ac8dfbc9d4da'}
for _p, _h in MODULES.items():
    assert sha256(Path(_p).read_bytes()).hexdigest() == _h, _p
from experiments import claude_i26_04_explicit_pairs as i4  # noqa: E402
from experiments import claude_k26_04_eligibility as k4  # noqa: E402

R = Path('experiments/results')
OUT = R / 'a27-05-exits'
PINS = {'i26-02-verified-vs-selected/positions.csv': 'b64bb4673c5b7431f2a9bea2380734967fc17e20e64689b68cbed4b15645e407',
        'j26-02-selected-times/originals.csv': '672a95e4173301daed630c39593bb68c329589352c64070a354166ce8cb15ab9',
        'l26-08-manuscript/claims.csv': '035341f833470bcde764aa3ce2a23c23b039c5eed3b1345174793eb62475c1fe'}


def pinned(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return list(csv.DictReader(io.StringIO(b.decode())))


def judge(row, digest, verdict):
    """(clean, bound, why) for one row's exit record."""
    e = row.get('exit')
    if e is None:
        return None
    ev = e.get('last_event') or {}
    why = []
    clean = e.get('returncode') == 0 and e.get('signal') is None
    if e.get('returncode') != 0:
        why.append(f"returncode {e.get('returncode')}")
    if e.get('signal') is not None:
        why.append(f"signal {e.get('signal')}")
    if ev.get('sha256') != digest:
        why.append(f"final event digest {str(ev.get('sha256'))[:16]} is not the row's input {digest[:16]}")
    if ev.get('final') != 'certified':
        why.append(f"final event {ev.get('final')!r}")
    if verdict and ev.get('answer') is not (verdict == 'SAT'):
        why.append(f"answer {ev.get('answer')!r} against verdict {verdict}")
    return dict(clean=clean, bound=clean and not why, why='; '.join(why))


def census(raw, positions, archive, selected, serial, pair_sides, relation):
    """Every exit record with its binding; counts per population."""
    rows = []
    for at, p in positions.items():
        call = raw[at][0]
        a = archive.get(p['digest'])
        j = judge(call, p['digest'], a['verdict'] if a else '')
        if j is None:
            continue
        e, ev = call['exit'], call['exit'].get('last_event') or {}
        rows.append(dict(
            position=at, log=p['log'], section=p['section'], digest=p['digest'],
            population='checked' if a else 'AS9', id=a['id'] if a else '', verdict=a['verdict'] if a else '',
            cls=p['cls'], arm=call.get('arm', ''), returncode=e.get('returncode'), signal=e.get('signal'),
            events=e.get('events'), final=ev.get('final'), route=ev.get('route'), answer=ev.get('answer'),
            event_sha256=ev.get('sha256'), event_cpu=str(ev.get('cpu')), clean=j['clean'], bound=j['bound'],
            why=j['why'], receipt=relation.get(at, ''), selected=at in selected, serial_selected=at in serial,
            pair_side=at in pair_sides))
    fit = [at for at, p in positions.items() if p['cls'] == 'fit' and p['digest'] in archive]
    unmatched = [at for at in fit if relation[at] == 'no verified record']
    by = {r['position']: r for r in rows}

    def count(ats):
        ats = list(ats)
        return dict(positions=len(ats), exit_records=sum(a in by for a in ats),
                    clean=sum(a in by and by[a]['clean'] for a in ats),
                    clean_and_bound=sum(a in by and by[a]['bound'] for a in ats))
    counts = {'all 480 positions': count(positions),
              '282 fit positions on checked inputs': count(fit),
              '30 of the 282 without a verified receipt': count(unmatched),
              '252 of the 282 with a verified receipt': count(a for a in fit if a not in unmatched),
              '215 selected calls': count(selected),
              '16 serial selected calls': count(serial),
              '120 sides of the 60 explicit pairs': count(pair_sides)}
    return rows, fit, unmatched, counts


def main():
    raw, positions, archive, as9, sel = k4.load_inputs()
    selected = set(sel.values())
    i2 = {r['position']: r for r in pinned('i26-02-verified-vs-selected/positions.csv')}
    relation = {a: r['relation'] for a, r in i2.items()}
    j2 = {r['source']: r for r in pinned('j26-02-selected-times/originals.csv')}
    serial = {r['timing_call'] for r in j2.values() if r['timing_call'] and r['timing'].endswith(', serial')}
    pairs, _, problems = i4.check(raw, positions)
    assert not problems
    pair_sides = {r['position'] for _, rs, _ in pairs for r in rs}
    assert (len(positions), len(selected), len(serial), len(pairs), len(pair_sides)) == (480, 215, 16, 60, 120)
    assert selected == {r['timing_call'] for r in j2.values() if r['timing_call']}
    rows, fit, unmatched, counts = census(raw, positions, archive, selected, serial, pair_sides, relation)
    assert set(fit) == set(i2) and len(fit) == 282 and len(unmatched) == 30
    five = [r for r in rows if r['position'] in fit and r['clean']]
    assert len(five) == 5 and all(r['bound'] and r['position'] in unmatched for r in five)

    # the 30 without a verified receipt
    by_src = {h: at for h, at in sel.items()}
    um = []
    for at in sorted(unmatched, key=lambda a: (positions[a]['log'], int(positions[a]['index'] or 0), a)):
        p, a = positions[at], archive[positions[at]['digest']]
        s = by_src.get(p['digest'])
        um.append(dict(position=at, id=a['id'], verdict=a['verdict'], log=p['log'], section=p['section'],
                       arm=raw[at][0].get('arm', ''), clock_plus_checker=p['clock_plus_checker'],
                       exit_record='clean, bound' if any(r['position'] == at for r in five) else
                       'none' if raw[at][0].get('exit') is None else 'present, not clean',
                       original_timed_by=s or '', same_input_receipts=sum(
                           relation.get(b, '').startswith('verified') for b in fit
                           if positions[b]['digest'] == p['digest'])))
    um_counts = dict(
        by_log=Counter(r['log'] for r in um), by_verdict=Counter(r['verdict'] for r in um),
        originals=len({r['id'] for r in um}),
        originals_timed_by_another_call=len({r['id'] for r in um if r['original_timed_by']}),
        originals_with_a_verified_receipt_elsewhere=len({r['id'] for r in um if r['same_input_receipts']}),
        with_exit_record=Counter(r['exit_record'] for r in um))

    # what L26-08 recomputed, and the same counts from the raw rows
    basis = {'None of these 215': ('215 selected calls',),
             'The five clean exits': ('282 fit positions on checked inputs', '30 of the 282 without a verified receipt'),
             'Fourteen receipts': ('16 serial selected calls',),
             'No paired row': ('120 sides of the 60 explicit pairs', '215 selected calls')}
    l26_08 = []
    for r in pinned('l26-08-manuscript/claims.csv'):
        key = next((k for k in basis if r['statement'].startswith(k)), None)
        if key:
            l26_08.append(dict(line=r['line'], statement=r['statement'], l26_08_source=r['source'],
                               l26_08_recomputed=r['recomputed'],
                               from_raw_rows={k: counts[k] for k in basis[key]}))
    assert len(l26_08) == 4

    ctl = controls(raw, positions, archive, selected, serial, pair_sides, relation, five)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'exits.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r['log'], r['position'])))
    with (OUT / 'unmatched.csv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(um[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(um)
    allx = Counter((r['population'], r['cls'], 'clean' if r['clean'] else 'not clean',
                    'bound' if r['bound'] else 'not bound') for r in rows)
    summary = dict(
        task='A27-05', modules=MODULES, pins=PINS, counts=counts,
        exit_records_by_population_class=[dict(population=k[0], cls=k[1], clean=k[2], bound=k[3], n=n)
                                          for k, n in sorted(allx.items())],
        exit_records_by_log=Counter(r['log'] + ' ' + r['section'] for r in rows),
        five=[{k: r[k] for k in ('position', 'id', 'verdict', 'returncode', 'signal', 'final', 'answer',
                                 'event_sha256', 'event_cpu', 'receipt')} for r in five],
        unmatched=um_counts, l26_08=l26_08)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, sort_keys=True, default=str) + '\n')
    (OUT / 'controls.json').write_text(json.dumps(dict(task='A27-05', controls=ctl), indent=1, sort_keys=True,
                                                  default=str) + '\n')
    print(json.dumps(dict(counts=counts, unmatched=um_counts), indent=1, default=str))
    for k, v in ctl.items():
        print(k, '|', v['clean_and_bound_on_282'], v['findings'][:2])


def controls(raw, positions, archive, selected, serial, pair_sides, relation, five):
    out = {}
    a, b = five[0]['position'], five[1]['position']
    s0 = sorted(selected)[0]

    def case(name, edit):
        c = {k: [copy.deepcopy(x) for x in v] for k, v in raw.items()} if edit else raw
        if edit:
            edit(c)
        rows, fit, unmatched, counts = census(c, positions, archive, selected, serial, pair_sides, relation)
        bad = [f"{r['position']}: {r['why']}" for r in rows if r['position'] in fit and not r['bound']
               and (r['clean'] or r['position'] in (a, b, s0))]
        out[name] = dict(clean_and_bound_on_282=counts['282 fit positions on checked inputs']['clean_and_bound'],
                         exits_on_selected=counts['215 selected calls']['exit_records'],
                         findings=sorted(bad))

    def ev(at):
        return lambda c: c[at][0]['exit']
    case('unchanged', None)
    case(f'final event of {a} replaced by that of {b}',
         lambda c: c[a][0]['exit'].__setitem__('last_event', copy.deepcopy(c[b][0]['exit']['last_event'])))
    case(f'exit records of {a} and {b} swapped',
         lambda c: (lambda x, y: (c[a][0].__setitem__('exit', y), c[b][0].__setitem__('exit', x)))(
             c[a][0]['exit'], c[b][0]['exit']))
    case(f'{a}: returncode 0 -> 1', lambda c: ev(a)(c).__setitem__('returncode', 1))
    case(f'{a}: signal 9', lambda c: ev(a)(c).__setitem__('signal', 9))
    case(f'{a}: final event declined', lambda c: ev(a)(c)['last_event'].__setitem__('final', 'declined'))
    case(f'{a}: answer false (UNSAT claimed for a SAT input)',
         lambda c: ev(a)(c)['last_event'].__setitem__('answer', False))
    case(f'{a}: exit record removed', lambda c: c[a][0].pop('exit'))
    case(f'exit record of {a} moved onto the selected call {s0}',
         lambda c: c[s0][0].__setitem__('exit', c[a][0].pop('exit')))
    case(f'final event digest of {a} replaced by its own input digest (unchanged)',
         lambda c: ev(a)(c)['last_event'].__setitem__('sha256', positions[a]['digest']))
    return out


if __name__ == '__main__':
    main()
