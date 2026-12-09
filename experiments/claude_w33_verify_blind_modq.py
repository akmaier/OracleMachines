"""W33: standalone verification of W8b's blind eo_modq certificates.

For every W8b input whose frozen-run decision came from eo_modq_blind, and
every W21 input decided by W8b's route, the certificate is re-derived
exactly as W8b's step does (plain + RUP pre-pass groups + units; candidate
moduli by occurrence counts; elimination for prime q, V104's all-ones
combination for composite q; first candidate whose certificate passes the
in-run check), written as `oracle-cert-1` eo_modq with "rup_exclusions":
true, and checked by verifier/verify_certificate.py. Tamper suite (each
must be rejected):
  drop_group    remove the last group
  shift_coef    change one coefficient by one (mod q, kept nonzero)
  wrong_q       q + 1
  foreign_group add a source clause (length >= 2) whose pair exclusions are
                not all RUP, with coefficient 1
Run from the repository root: python3 -m experiments.claude_w33_verify_blind_modq [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task W33.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v100_emit_parity as V100
import experiments.claude_v101_count3 as V101
import experiments.claude_v104_countq as V104
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_w8b_blind_modular as W8b
import experiments.claude_w21_heldout_amo as W21
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/w33-verify-blind-modq')


def certificate(cnf):
    gs = list(dict.fromkeys([tuple(g) for g in V101.groups(cnf)] + V100.prepass_groups(cnf) +
                            [c for c in cnf if len(c) == 1]))
    for q in W8b.modq_candidates([g for g in gs if len(g) >= 2]):
        if V104.is_prime(q):
            saved = V101.Q
            V101.Q = q
            try:
                combo = V101.solve([V101.group_equation(g) for g in gs])
            finally:
                V101.Q = saved
            if combo is None:
                continue
            cert = dict(q=q, rup_exclusions=True, groups=[[list(gs[j]), c] for j, c in sorted(combo.items())])
            if V109.check(cnf, cert):
                return cert
        else:
            cert = V104.find_q(cnf, q)
            if cert is not None and V101.check(cnf, cert):
                return dict(cert, rup_exclusions=True)
    return None


def foreign(cnf, cert):
    used = {tuple(g) for g, _ in cert['groups']}
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    cs = {frozenset(c) for c in cnf}
    for c in cnf:
        if len(c) >= 2 and tuple(c) not in used and len({abs(l) for l in c}) == len(c):
            if any(frozenset((-a, -b)) not in cs and not e.assumptions_conflict([a, b]) for a, b in combinations(c, 2)):
                return list(c)
    return None


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / 'certs'
    bad = d.parent / (d.name + '-tampered')
    d.mkdir(parents=True, exist_ok=True)
    bad.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    w8b_rows = {(r['group'], r['name']): r for r in json.loads((W8b.OUT / 'run.json').read_text())['rows']}
    xs = [(g, n, raw) for g, p, n, raw, t in W8b.items() if w8b_rows[(g, n)].get('w8b_step') == 'eo_modq_blind']
    w21_rows = json.loads((W21.OUT / 'run.json').read_text())['rows']
    xs += [('w21', f, raw) for (f, q, n, t, raw), r in zip(W21.items(), w21_rows) if r['w8b']]
    rows, tampered = [], {}
    for i, (g, n, raw) in enumerate(xs):
        cnf = [tuple(c) for c in raw]
        name = f'{i:04d}_{g}_{n}'.replace('/', '_')
        cert = certificate(cnf)
        if cert is None:
            rows.append(dict(name=name, status='not_reproduced'))
            continue
        full = dict(kind='eo_modq', **cert)
        V100.write(d, name, cnf, full)
        rows.append(dict(name=name, status='emitted', q=cert['q'], groups=len(cert['groups'])))
        q = cert['q']
        t = json.loads(json.dumps(full))
        t['groups'] = t['groups'][:-1]
        V100.write(bad, f'{name}__drop_group', cnf, t)
        t = json.loads(json.dumps(full))
        t['groups'][0][1] = (t['groups'][0][1] + 1) % q or 1
        if t['groups'][0][1] != full['groups'][0][1]:
            V100.write(bad, f'{name}__shift_coef', cnf, t)
        t = json.loads(json.dumps(full))
        t['q'] = q + 1
        V100.write(bad, f'{name}__wrong_q', cnf, t)
        fg = foreign(cnf, cert)
        if fg is not None:
            t = json.loads(json.dumps(full))
            t['groups'].append([fg, 1])
            V100.write(bad, f'{name}__foreign_group', cnf, t)
        for m in ('drop_group', 'shift_coef', 'wrong_q', 'foreign_group'):
            if (bad / f'{name}__{m}.cert.json').exists():
                tampered[f'{name}__{m}'] = m
        print(json.dumps(rows[-1]), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    tv = V100.verify(bad)
    s = dict(inputs=len(xs), emitted=sum(r['status'] == 'emitted' for r in rows),
             verified=sum(r.get('verified', False) for r in rows),
             not_reproduced=[r['name'] for r in rows if r['status'] != 'emitted'],
             failed=[(r['name'], r['reason']) for r in rows if r['status'] == 'emitted' and not r['verified']],
             by_q=dict(Counter(r['q'] for r in rows if r['status'] == 'emitted')),
             verify_cpu=round(sum(r.get('verify_cpu') or 0 for r in rows), 2),
             tampered=dict(Counter(tampered.values())),
             tampered_accepted=[n for n, x in tv.items() if x['verified']],
             tampered_rejected=sum(not x['verified'] for x in tv.values()),
             tamper_reasons=dict(Counter(x['reason'] for x in tv.values())))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
