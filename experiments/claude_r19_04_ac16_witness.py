"""R19-04: witness files for AG2's four replayed sources (D17-P16-C: AC16.decide checks in-process only). For each
source the membership test of its cell (AC16.tests) gives the recognition; the witness is extracted exactly as AC16's
decide stage computes it -- C2: X150.decide's model or RUP proof in input numbering; C4: AB3.check_syntactic's lifting
of X150.decide's template witness through the recovered variable map -- and written beside the original bytes as
oracle-model-1 / oracle-cert-1 (rup), then checked by verify_model / verifier/verify_certificate_v11.py in a separate
process. AC16 and AB3 are not changed.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_04_ac16_witness WORK
Written by Opus (Claude Opus 5.5) for todo.md task R19-04.
"""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/r19-04-ac16-witness')
IDS = ('ab3:12_64_sat', 'ab3:12_16_sat', 'ab3:10_64_unsat:canonical', 'ab3:2_4_unsat')


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ac16_ordered_cells as AC16
    import experiments.claude_ag2_cap_ledger as AG2
    import experiments.claude_x150_adder_route as X150
    from experiments.claude_r19_batch1 import v11, vm
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    its = {sid: hx for sid, hx, _, _ in AG2.items()}
    out = []
    for sid in IDS:
        raw = bytes.fromhex(its[sid])
        h = hashlib.sha256(raw).hexdigest()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        T = AC16.tests(cnf, raw)
        cell = next(c for c in ('C2', 'C4') if T[c]() is not None)
        rec = T[cell]()
        if cell == 'C2':
            s, t, R = rec
            v, ev, _ = X150.decide(s, t, R)
            model = ev if v == 'SAT' else None
            lines = None if v == 'SAT' else ev
        else:
            s, t, R, tv = rec
            v, cert, _ = X150.decide(s, t, R)
            if v == 'SAT':
                model = {abs(tv[x]): (val if tv[x] > 0 else not val) for x, val in cert.items() if x in tv}
                lines = None
            else:
                model = None
                lines = [[tv[abs(l)] * (1 if l > 0 else -1) for l in ln] for ln in cert]
        nm = sid.replace(':', '_')
        (work / f'{nm}.cnf').write_bytes(raw)
        if v == 'SAT':
            (work / f'{nm}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(x for x, b in model.items() if b))))
            chk = vm(work / f'{nm}.model.json')
        else:
            (work / f'{nm}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
            (work / f'{nm}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'{nm}.rup')))
            chk = v11(work / f'{nm}.cert.json')
        out.append(dict(id=sid, sha256=h, cell=cell, verdict=v, witness='model' if v == 'SAT' else f'rup ({len(lines)} lines)', **chk))
        print(json.dumps(out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
