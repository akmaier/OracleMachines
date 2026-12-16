"""AC16: an ordered partition of arbitrary finite CNFs into recognizable cells with an explicit remainder.

Cells, in order (a source belongs to the FIRST cell whose membership test accepts it, so the cells are disjoint by
construction; the remainder is everything no test accepts):
  C0 trivial    no clauses (SAT) or an empty clause (UNSAT)
  C1 table      AB1.recognize_guarded (exact Y11 table chain, canonical numbering)      decide AA16.decide
  C2 adder      AB2.recognize_guarded (exact AA5 adder chain, canonical numbering)      decide X150.decide
  C3 ordering   X222.fast_detect (ordering principle, any numbering)                   decide X192.cert_for, check v10
  C4 blind      X154.recover + AB3's bijection / multiset test (ripple adder under a signed permutation)
                                                                                         decide X150.decide, lifted
  C5 mixed      AC4's frozen mixed table / adder chain rule                              decide AC4.decide
  C6 capacity   X60.holes_of finds pigeons and n >= 2 holes with (m - 1) divisible by n  membership only (the class
                proofs behind it -- CDCL per class or a stored table -- have no polynomial bound)
  C7 remainder  none of the above (decided, if at all, by the portfolio's search fallbacks)
Every membership test is run on every source (5 s cap each) so the overlaps of the unordered predicates are measured;
the ordered cell's decision and witness check run for C0-C5 (10 s cap) and are checked on the source's own clauses
(model evaluation or check_rup / v10). Sources: all 3,500 W6 sources, AB3's 36 signed adder positives, AC4's 28
development chains (canonical + signed).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac16_ordered_cells W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AC16.
"""
from collections import Counter
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/ac16-ordered-cells')
CELLS = ('C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6')


def tests(cnf, raw):
    import experiments.claude_ab1_guarded_recognizer as AB1
    import experiments.claude_ab2_adder_recognizer_audit as AB2
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x222_ordering_index as X222
    import experiments.claude_x60_shape_classes as X60

    def c4():
        rec = X154.recover(cnf)
        if rec is None:
            return None
        chk = AB3.check_syntactic(cnf, rec)
        return rec if chk['bijection'] and chk['multiset'] else None

    def c6():
        fam, holes = X60.holes_of(cnf)
        return (len(fam), len(holes)) if len(holes) >= 2 and (len(fam) - 1) % len(holes) == 0 else None
    return dict(
        C0=lambda: True if (not cnf or any(len(c) == 0 for c in cnf)) else None,
        C1=lambda: AB1.recognize_guarded(cnf),
        C2=lambda: AB2.recognize_guarded(cnf),
        C3=lambda: X222.fast_detect([c for c in cnf if len(c) >= 2]),
        C4=c4,
        C5=lambda: (lambda r: r[0])(M.recognize_mixed(cnf)),
        C6=c6)


def decide(cell, rec, cnf, raw):
    import experiments.claude_aa16_fixed_scheme as AA16
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_x150_adder_route as X150
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    if cell == 'C0':
        return ('SAT', True) if not cnf else ('UNSAT', True)
    if cell == 'C1':
        s, t, R = rec
        v, ev, *_ = AA16.decide(s, t, R)
        ok = ev if v == 'SAT' else VC.check_rup(VC.normalize([list(c) for c in cnf]), ev)[0]
        return v, bool(ok)
    if cell == 'C2':
        s, t, R = rec
        v, ev, _ = X150.decide(s, t, R)
        if v == 'SAT':
            ok = all(any(ev.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        else:
            ok = VC.check_rup(VC.normalize([list(c) for c in cnf]), ev)[0]
        return v, bool(ok)
    if cell == 'C3':
        import experiments.claude_x192_ordering_kind as X192
        import verify_certificate_v10 as V10
        cset, _ = V10.read_index(raw)
        cert = dict(X192.cert_for(rec[0], rec[1], raw), format='oracle-cert-10')
        ok, _ = V10.verify_read(raw, cset, cert)
        return 'UNSAT', bool(ok)
    if cell == 'C4':
        chk = AB3.check_syntactic(cnf, rec)
        return chk['verdict'], bool(chk['lifted'])
    if cell == 'C5':
        v, ev = M.decide(rec)
        return v, bool(M.check(cnf, v, ev))
    return None, None


def one(item):
    sid, path, hexraw, truth = item
    sys.path.insert(0, 'verifier')
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    raw = Path(path).read_bytes() if path else bytes.fromhex(hexraw)
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    T = tests(cnf, raw)
    row = dict(id=sid, truth=truth, clauses=len(cnf), bytes=len(raw), member={}, mcpu={})
    recs = {}
    for c in CELLS:
        t0 = time.process_time()
        try:
            r = V93.run_slice(T[c], 5.0)
            row['member'][c] = r is not None and r is not False
        except (V93.Slice, TimeoutError):
            row['member'][c] = 'cap'
            r = None
        except Exception as e:
            row['member'][c] = f'error {type(e).__name__}'
            r = None
        row['mcpu'][c] = round(time.process_time() - t0, 4)
        if row['member'][c] is True:
            recs[c] = r
    cell = next((c for c in CELLS if row['member'][c] is True), 'C7')
    row['cell'] = cell
    if cell in ('C0', 'C1', 'C2', 'C3', 'C4', 'C5'):
        t0 = time.process_time()
        try:
            v, ok = V93.run_slice(lambda: decide(cell, recs[cell], cnf, raw), 10.0)
            row.update(verdict=v, checked=ok)
        except (V93.Slice, TimeoutError):
            row.update(verdict='cap', checked=None)
        except Exception as e:
            row.update(verdict=f'error {type(e).__name__}', checked=None)
        row['dcpu'] = round(time.process_time() - t0, 4)
    return row


def items(w6):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_chain as M
    import experiments.claude_ac4_mixed_eval as E
    out = []
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        out.append((f"w6:{s['id']}", str(Path(w6) / 'src' / f"{s['id']}.cnf"), '', s['truth']))
    enc = lambda cnf: (f'p cnf {max(abs(l) for c in cnf for l in c)} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode().hex()
    for s in (2, 4, 6, 8, 10, 12):
        for t in (4, 16, 64):
            St, Ru, Rs = E.end_sets(s, t)
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                out.append((f'ab3:{s}_{t}_{tag}', '', enc(AB3.signed_perm(AA5.adder_build(s, t, R)[0], f'ab3:{s}:{t}:{tag}')), tag == 'sat'))
    for s in (2, 3):
        St, Ru, Rs = E.end_sets(s, 4)
        for pat in ('TATA', 'ATAT', 'TTAA', 'TTTT', 'AAAA'):
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf, _, _ = M.mixed(s, 4, pat, R)
                out.append((f'ac4:{s}_{pat}_{tag}:canonical', '', enc(cnf), tag == 'sat'))
                out.append((f'ac4:{s}_{pat}_{tag}:signed', '', enc(AB3.signed_perm(cnf, f'ac16:{s}:{pat}:{tag}')), tag == 'sat'))
    return out


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    its = items(w6)
    rows = []
    with Pool(3, maxtasksperchild=50) as pool:
        for r in pool.imap(one, its, chunksize=4):
            rows.append(r)
            if len(rows) % 250 == 0:
                print(len(rows), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    summarize(rows)


def summarize(rows):
    def grp(r):
        return r['id'].split(':')[0]
    s = dict(n=len(rows), by_source={g: dict(Counter(r['cell'] for r in rows if grp(r) == g)) for g in sorted({grp(r) for r in rows})})
    s['cells'] = {}
    for c in CELLS + ('C7',):
        rs = [r for r in rows if r['cell'] == c]
        mc = sorted(r['mcpu'][c] for r in rows if c in r['mcpu'])
        s['cells'][c] = dict(n=len(rs),
                             membership_cpu=dict(median=mc[len(mc) // 2] if mc else None, max=mc[-1] if mc else None, caps=sum(r['member'].get(c) == 'cap' for r in rows)),
                             verdicts=dict(Counter(f"{r.get('verdict')}/{r.get('checked')}" for r in rs)),
                             wrong=sum(1 for r in rs if r.get('verdict') in ('SAT', 'UNSAT') and r['truth'] in (True, False) and (r['verdict'] == 'SAT') != r['truth']),
                             decide_cpu_max=max((r.get('dcpu', 0) for r in rs), default=None))
    s['overlaps'] = {f'{a}&{b}': sum(1 for r in rows if r['member'].get(a) is True and r['member'].get(b) is True)
                     for i, a in enumerate(CELLS) for b in CELLS[i + 1:]}
    s['overlaps'] = {k: v for k, v in s['overlaps'].items() if v}
    s['multi_member'] = sum(1 for r in rows if sum(r['member'].get(c) is True for c in CELLS) >= 2)
    s['errors'] = dict(Counter(f"{c}:{v}" for r in rows for c, v in r['member'].items() if isinstance(v, str)))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'summarize':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')])
    else:
        main(sys.argv[1])
