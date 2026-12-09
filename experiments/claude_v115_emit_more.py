"""V115: standalone verification of V95, V109 and V110 certificates.

Emits, in the `oracle-cert-1` format, and verifies with
verifier/verify_certificate.py:
  * V95's ordering-principle refutations (kind `rup`, generated lemmas);
  * V109's `eo_modq` certificates with RUP-derived exclusions (rup_exclusions);
  * V110's `linear_modq` certificates (q = 3 and 5).
Tamper suite: rup -- drop the middle lemma; eo_modq -- shift a coefficient;
linear_modq -- shift a vertex term's constant.
Run from the repository root: python3 -m experiments.claude_v115_emit_more [OUTDIR]
Written by Opus (Claude Opus 5.5) for todo.md task V115.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import experiments.claude_v95_ordering_proofs as V95
import experiments.claude_v100_emit_parity as V100
import experiments.claude_v107_emit_linear as V107
import experiments.claude_v109_modq_heldout as V109
import experiments.claude_v110_random_3lin as V110
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-v115-more-certificates')
DEFAULT = OUT / 'certs'


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    bad = d.parent / (d.name + '-tampered')
    d.mkdir(parents=True, exist_ok=True)
    bad.mkdir(parents=True, exist_ok=True)
    rows, tampered = [], {}

    def emit(name, cnf, cert, kind, ok, tamper):
        if kind == 'rup':
            V100.write(d, name, cnf, dict(kind='rup', proof=f'{name}.rup'))
            (d / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in cert))
        else:
            V100.write(d, name, cnf, cert)
        rows.append(dict(name=name, kind=kind, in_run_check=ok))
        t_name, t_cert = tamper
        if kind == 'rup':
            V100.write(bad, t_name, cnf, dict(kind='rup', proof=f'{t_name}.rup'))
            (bad / f'{t_name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in t_cert))
        else:
            V100.write(bad, t_name, cnf, t_cert)
        tampered[t_name] = kind
    for fam, n, raw, truth in V95.instances():
        if truth or n > 40:
            continue
        cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
        det = V95.detect(cnf)
        if det is None:
            continue
        p = V95.proof(*det)
        name = f'v95__{fam}_{n}'
        emit(name, [tuple(c) for c in raw], p, 'rup', True,
             (f'{name}__drop_lemma', p[:len(p) // 2] + p[len(p) // 2 + 1:]))
    for fam, q, n, raw, truth in V109.instances():
        if truth:
            continue
        cnf = [tuple(c) for c in raw]
        cert = V109.find(cnf, q)
        if cert is None:
            continue
        ok = V109.check(cnf, cert)
        name = f'v109__{fam}_{n}'
        full = dict(kind='eo_modq', **cert)
        t = json.loads(json.dumps(full))
        t['groups'][0][1] = (t['groups'][0][1] + 1) % q or 1
        emit(name, cnf, full, 'eo_modq', ok, (f'{name}__shift_coef', t))
    for fam, q, n, ratio, raw, truth in V110.instances():
        if truth:
            continue
        cnf = [tuple(c) for c in raw]
        cert = V110.find(cnf, q)
        if cert is None:
            continue
        ok = V110.check(cnf, cert)
        f = V107.to_file(cert)
        name = f'v110__{fam}_{n}_{ratio}'
        t = json.loads(json.dumps(f))
        vt = next((i for i, x in enumerate(t['terms']) if x['kind'] == 'vertex'), 0)
        t['terms'][vt]['c'] = (t['terms'][vt]['c'] + 1) % q
        emit(name, cnf, f, 'linear_modq', ok, (f'{name}__shift_const', t))
    ver = V100.verify(d)
    for r in rows:
        v = ver.get(r['name'])
        r['verified'] = bool(v and v['verified'])
        r['verify_cpu'] = v and v['cpu']
        r['reason'] = v and v['reason']
    tv = V100.verify(bad)
    s = dict(by_kind={k: dict(emitted=sum(r['kind'] == k for r in rows), verified=sum(r['kind'] == k and r['verified'] for r in rows))
                      for k in ('rup', 'eo_modq', 'linear_modq')},
             disagreements=[r['name'] for r in rows if r['in_run_check'] != r['verified']],
             failed=[(r['name'], r['reason']) for r in rows if not r['verified']][:10],
             verify_cpu=round(sum(r['verify_cpu'] or 0 for r in rows), 2),
             tampered=dict(Counter(tampered.values())),
             tampered_accepted=[n for n, x in tv.items() if x['verified']],
             tampered_rejected=sum(not x['verified'] for x in tv.values()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
