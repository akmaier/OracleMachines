"""Z20-12: (a) the recognition record of AH4's Mycielski member 55935dea72a4d565 (Y20-23: v7k23 timeout, gate 0.9 s):
AK6.recognize (chi - 1 only) and V20-23.recognize_any (any k < chi - 1 via the embedded M_(k+1)) -- depth, colours,
skipped peels; (b) W20-08's Mycielski gate (recognize_any + V20-07 merged-lift certificate + in-process
verify_certificate_v13_hints check, 8 s slice) on the historical panels: AK6's 29 sources (AH4's eight, M7 at 6 colours,
20 one-edge controls; experiments.claude_ak6_mycielski_route.sources()) and AK7's 12 lifted graphs mu^j(G), G in {C7, C9,
K4, Petersen}, j = 1-3, at chi - 1 = chi(G) - 1 + j colours (AH4.colouring; not blinded -- the gate is name-blind).
Per source: gate result (certified UNSAT / declined + reason), CPU; truth where known. A certified result is checked by
v13_hints, so it cannot be wrong; the question is which members the gate decides.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_12_myc_panels SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task Z20-12.
"""
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/z20-12-myc-panels')


def gate(b):
    import verify_certificate_v13_hints as V13H
    import experiments.claude_v20_07_constructive_hints as V07
    import experiments.claude_v20_23_m9_six as V23
    import experiments.claude_v93_cdcl_slice as V93
    t = time.process_time()
    why = [None]

    def attempt():
        rec, adj = V23.recognize_any(b)
        if rec is None:
            why[0] = adj
            return None
        why[0] = dict(depth=rec['depth'], k=rec['k'], skipped=rec['skipped'])
        defs, hp = V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
        ok, r = V13H.check_hinted(b, dict(defs=defs, proof=hp))
        return dict(verified=ok, reason=r, defs=len(defs), lines=len(hp))
    try:
        r = V93.run_slice(attempt, 8.0)
        res = 'declined' if r is None and why[0] is not None and not isinstance(why[0], dict) else (
            'timeout' if r is None else ('UNSAT' if r['verified'] is True else 'rejected'))
    except V93.Slice:
        r, res = None, 'timeout'
    return dict(result=res, recognition=why[0], cert=r, cpu=round(time.process_time() - t, 3))


def main(scratch):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_ak7_general_lift as AK7
    import experiments.claude_ah4_mycielski as AH4
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(load_start=os.getloadavg())
    p = Path(scratch) / 'u1906' / 'src' / '55935dea72a4d565.cnf'
    b = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
    rec, why = AK6.recognize(b)
    st, _ = AK6.colouring_structure(b)
    res['ah4_55935dea'] = dict(clauses=len(b), vertices=len(st[0]) if st else None, colours=st[2] if st else None,
                               ak6_recognize='recognised (chi - 1)' if rec else why,
                               gate=gate(b))
    print(json.dumps(res['ah4_55935dea'], default=str), flush=True)
    rows = []
    for s in AK6.sources():
        r = gate(s['cnf'])
        rows.append(dict(panel='AK6', kind=s['kind'], graph=s['graph'], colours=s['colours'], truth=s['truth'], **r))
        print(json.dumps(rows[-1], default=str), flush=True)
    for name, ((n0, E0), chi) in AK7.bases().items():
        n, E = n0, E0
        for j in (1, 2, 3):
            n, E = AK7.mu(n, E)
            cnf = [tuple(c) for c in AH4.colouring(n, E, chi - 1 + j)]
            r = gate(cnf)
            rows.append(dict(panel='AK7', kind='lift', graph=f'mu^{j}({name})', colours=chi - 1 + j, truth=False, **r))
            print(json.dumps(rows[-1], default=str), flush=True)
    res['rows'] = rows
    res['load_end'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(res, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
