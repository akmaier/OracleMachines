"""AG2: AC16's cap accounting, fixed in a fresh versioned ledger (AC16's historical run.jsonl is left unchanged).

The defect: AC16 calls V93.run_slice, which returns None when the slice expires. A membership test that declines also
returns None, so an expired test and a true decline serialize identically as member=False (the 'cap' branch is
unreachable). Six C5 memberships in AC16's ledger sat at 5.00-5.01 s: caps recorded as declines.
Fix (ledger version 'ag2-1'): slice() below raises its own expiry exception out of the timed call and returns
(status, value, cpu) with status one of
  accept      the test returned a recognition (not None / False)
  decline     the test completed and returned None / False
  cap         the CPU slice expired before the test completed
  error       the test raised (type recorded)
and for the decision stage: accept (checked), verification_failure (verdict returned, witness check False), cap, error.
Demonstration: a function that returns None at once and one that loops past the slice, both through V93.run_slice
(identical None) and through slice() (decline vs cap).
Rerun: the six flagged C5 members (AB3 signed adder chains s = 10 / 12, t = 16 / 64), their siblings (the same chain
in canonical numbering, and under a second signed seed), and one fast miss (ab3:2_4_unsat, C5 declined in 0.6 ms);
every membership test at the 5 s cap and again at a 60 s cap (to resolve the caps); decision at 10 s.
Overlaps: recomputed on AC16's full ledger with every membership at >= 4.95 s treated as unknown, giving each pairwise
overlap as [lower, upper]; then tightened with this rerun's 60 s outcomes for the six.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag2_cap_ledger
Written by Opus (Claude Opus 5.5) for todo.md task AG2.
"""
import json
from multiprocessing import Pool
from pathlib import Path
import signal
import sys
import time

OUT = Path('experiments/results/ag2-cap-ledger')
VERSION = 'ag2-1'


class Expired(Exception):
    pass


def slice(fn, seconds):
    def on(*_):
        raise Expired
    old = signal.signal(signal.SIGPROF, on)
    t0 = time.process_time()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        v = fn()
        signal.setitimer(signal.ITIMER_PROF, 0)
        return ('accept' if v is not None and v is not False else 'decline'), v, round(time.process_time() - t0, 4)
    except Expired:
        return 'cap', None, round(time.process_time() - t0, 4)
    except Exception as e:
        signal.setitimer(signal.ITIMER_PROF, 0)
        return f'error {type(e).__name__}', None, round(time.process_time() - t0, 4)
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def demo():
    import experiments.claude_v93_cdcl_slice as V93

    def decline():
        return None

    def spin():
        x = 0
        while True:
            x += 1
    old = dict(decline=repr(V93.run_slice(decline, 0.5)), timeout=repr(V93.run_slice(spin, 0.5)))
    new = dict(decline=slice(decline, 0.5)[0], timeout=slice(spin, 0.5)[0])
    return dict(v93_run_slice=old, ag2_slice=new, old_identical=old['decline'] == old['timeout'], new_distinct=new['decline'] != new['timeout'])


def one(item):
    sid, hexraw, truth, cap = item
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac16_ordered_cells as AC16
    import verify_model as VM
    raw = bytes.fromhex(hexraw)
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    T = AC16.tests(cnf, raw)
    row = dict(version=VERSION, id=sid, truth=truth, membership_cap=cap, member={}, mcpu={})
    recs = {}
    for c in AC16.CELLS:
        st, v, cpu = slice(T[c], cap)
        row['member'][c], row['mcpu'][c] = st, cpu
        if st == 'accept':
            recs[c] = v
    acc = [c for c in AC16.CELLS if row['member'][c] == 'accept']
    unknown = [c for c in AC16.CELLS if row['member'][c] == 'cap' or row['member'][c].startswith('error')]
    first = next((c for c in AC16.CELLS if row['member'][c] != 'decline'), 'C7')
    row['cell'] = first if row['member'].get(first) == 'accept' or first == 'C7' else f'unknown (first undecided test {first})'
    row['accepted'], row['unknown'] = acc, unknown
    if row['cell'] in ('C0', 'C1', 'C2', 'C3', 'C4', 'C5'):
        st, v, cpu = slice(lambda: AC16.decide(row['cell'], recs[row['cell']], cnf, raw), 10.0)
        if st == 'accept':
            verdict, ok = v
            row['decision'] = 'accept' if ok else 'verification_failure'
            row['verdict'] = verdict
        else:
            row['decision'] = st
        row['dcpu'] = cpu
    return row


def items():
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_eval as E
    enc = lambda cnf: (f'p cnf {max(abs(l) for c in cnf for l in c)} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode().hex()
    out = []
    for s, t in ((10, 64), (12, 16), (12, 64), (2, 4)):
        St, Ru, Rs = E.end_sets(s, t)
        for tag, R in (('unsat', Ru), ('sat', Rs)):
            if (s, t) == (2, 4) and tag == 'sat':
                continue
            base = AA5.adder_build(s, t, R)[0]
            role = 'fast_miss' if (s, t) == (2, 4) else 'flagged'
            out.append((f'ab3:{s}_{t}_{tag}', enc(AB3.signed_perm(base, f'ab3:{s}:{t}:{tag}')), tag == 'sat', role))
            if role == 'flagged':
                out.append((f'ab3:{s}_{t}_{tag}:canonical', enc(base), tag == 'sat', 'sibling_canonical'))
                out.append((f'ab3:{s}_{t}_{tag}:seed2', enc(AB3.signed_perm(base, f'ag2:{s}:{t}:{tag}')), tag == 'sat', 'sibling_signed'))
    return out


def bounds(rows, unknown_of):
    import experiments.claude_ac16_ordered_cells as AC16
    C = AC16.CELLS
    out = {}
    for i, a in enumerate(C):
        for b in C[i + 1:]:
            lo = sum(1 for r in rows if r['member'].get(a) is True and r['member'].get(b) is True)
            hi = sum(1 for r in rows if (r['member'].get(a) is True or (r['id'], a) in unknown_of) and
                     (r['member'].get(b) is True or (r['id'], b) in unknown_of))
            if hi:
                out[f'{a}&{b}'] = [lo, hi]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = demo()
    its = items()
    with Pool(3, maxtasksperchild=1) as pool:
        rows5 = pool.map(one, [(sid, hx, t, 5.0) for sid, hx, t, role in its])
        rows60 = pool.map(one, [(sid, hx, t, 60.0) for sid, hx, t, role in its])
    role = {sid: r for sid, _, _, r in its}
    for r in rows5 + rows60:
        r['role'] = role[r['id']]
    hist = [json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')]
    unknown_hist = {(r['id'], c) for r in hist for c, v in r['mcpu'].items() if v >= 4.95}
    resolved = {(r['id'], c): r['member'][c] for r in rows60 for c in r['member'] if (r['id'], c) in unknown_hist}
    still = {k for k, v in resolved.items() if v != 'decline' and v != 'accept'} | (unknown_hist - set(resolved))
    hist2 = [dict(r, member={c: (resolved[(r['id'], c)] == 'accept') if (r['id'], c) in resolved and resolved[(r['id'], c)] in ('accept', 'decline')
                             else v for c, v in r['member'].items()}) for r in hist]
    s = dict(version=VERSION, demo=d,
             rerun_5s={r['id']: dict(role=r['role'], member={c: v for c, v in r['member'].items() if v != 'decline'}, cell=r['cell'],
                                     decision=r.get('decision'), verdict=r.get('verdict'), c5_cpu=r['mcpu']['C5']) for r in rows5},
             rerun_60s={r['id']: dict(member={c: v for c, v in r['member'].items() if v != 'decline'}, cell=r['cell'],
                                      decision=r.get('decision'), verdict=r.get('verdict'), c5_cpu=r['mcpu']['C5']) for r in rows60},
             historical_unknown_memberships=sorted(f'{a}:{b}' for a, b in unknown_hist),
             overlaps_historical_bounds=bounds(hist, unknown_hist),
             overlaps_after_60s=bounds(hist2, still),
             still_unknown=sorted(f'{a}:{b}' for a, b in still))
    (OUT / 'ledger.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows5 + rows60))
    (OUT / 'summary.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
