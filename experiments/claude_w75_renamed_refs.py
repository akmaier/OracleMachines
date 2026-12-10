"""W75: certificates with renamed references (oracle-cert-2).

verifier/verify_certificate_v2.py (new; verify_certificate.py unchanged)
accepts capacity_hall holes that reference a proof-carrying hole by a
variable renaming ("aux_offset" when the auxiliaries are a constant shift,
else "rename_to") instead of listing their clauses; it expands them and
runs v1's unchanged capacity check.
Converted: W63 (commander, explicit), W70 (commander, decision lists) for
k = 2..4, n = 8..128, and W66 (binary / product / bimander / Sinz, n = 8..128).
For each: v1 and v2 file bytes, both verified (v1 by verify_certificate.py,
v2 by verify_certificate_v2.py), verify CPU. Mutations of v2 certificates
(must all be rejected): two rename_to targets swapped; a non-injective
rename_to; an aux_offset one too large; a target outside the source.

Run from the repository root: python3 -m experiments.claude_w75_renamed_refs
Written by Opus (Claude Opus 5.5) for todo.md task W75.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v100_emit_parity as V100

sys.path.insert(0, 'verifier')
import verify_certificate as VC1   # noqa: E402
import verify_certificate_v2 as VC2   # noqa: E402

OUT = Path('experiments/results/w75-renamed-refs')


def to_v2(cert, force_rename_to=False):
    holes = cert['holes']
    out = []
    for h in holes:
        if 'ref' not in h:
            out.append(h)
            continue
        src = holes[h['ref']]
        m = {}
        for a, b in zip(src['lits'], h['lits']):
            m[abs(a)] = abs(b)
        for ca, cb in zip(src['local'], h['local']):
            for a, b in zip(ca, cb):
                assert m.setdefault(abs(a), abs(b)) == abs(b)
        lit_vars = {abs(a) for a in src['lits']}
        shifts = {m[v] - v for v in m if v not in lit_vars}
        new = {k: v for k, v in h.items() if k != 'local'}
        if len(shifts) == 1 and not force_rename_to:
            new['aux_offset'] = shifts.pop()
        else:
            new['rename_to'] = [m[v] for v in sorted(m)]
        out.append(new)
    c2 = dict(cert, holes=out)
    return c2


def write_v2(d, name, raw, cert2):
    V100.write(d, name, raw, cert2)                   # writes .cnf and .cert.json (format oracle-cert-1)
    p = d / f'{name}.cert.json'
    c = json.loads(p.read_text())
    c['format'] = 'oracle-cert-2'
    p.write_text(json.dumps(c))
    return p


def timed(f, p):
    t = time.process_time()
    ok, why = f(p)
    return ok, why, round(time.process_time() - t, 3)


def sources():
    import experiments.claude_w63_commander_explicit as W63
    import experiments.claude_w66_up_amo_php as W66
    import experiments.claude_w70_commander_small as W70
    for k in (2, 3, 4):
        for n in (8, 16, 32, 64, 128):
            raw, cert, _ = W70.certificate(k, n)
            yield 'w70', f'commander_{k}_{n}', raw, cert
            if n <= 64:
                raw, cert, _ = W63.certificate(k, n)
                yield 'w63', f'commander_{k}_{n}', raw, cert
    for enc in W66.ENCODERS:
        for n in (8, 16, 32, 64, 128):
            raw, cert, _ = W66.certificate(n, enc)
            yield 'w66', f'{enc}_{n}', raw, cert


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d1, d2 = OUT / 'v1', OUT / 'v2'
    d1.mkdir(exist_ok=True)
    d2.mkdir(exist_ok=True)
    rows = []
    for src, name, raw, cert in sources():
        nm = f'{src}_{name}'
        V100.write(d1, nm, raw, cert)
        p1 = d1 / f'{nm}.cert.json'
        p2 = write_v2(d2, nm, raw, to_v2(cert))
        ok1, why1, cpu1 = timed(VC1.verify, p1)
        ok2, why2, cpu2 = timed(VC2.verify, p2)
        ref = [h for h in json.loads(p2.read_text())['holes'] if 'ref' in h]
        rows.append(dict(source=src, name=name, v1_bytes=p1.stat().st_size, v2_bytes=p2.stat().st_size,
                         v1_verified=ok1, v1_reason=why1, v1_cpu=cpu1, v2_verified=ok2, v2_reason=why2, v2_cpu=cpu2,
                         refs_offset=sum('aux_offset' in h for h in ref), refs_rename_to=sum('rename_to' in h for h in ref)))
        print(json.dumps(rows[-1]), flush=True)
        p1.unlink()
        (d1 / f'{nm}.cnf').unlink()
        if not (src == 'w70' and name == 'commander_2_8'):
            p2.unlink()
            (d2 / f'{nm}.cnf').unlink()
    # mutations on W70 commander_2_8 (rename_to form) and its aux_offset form
    import experiments.claude_w70_commander_small as W70
    raw, cert, _ = W70.certificate(2, 8)
    dm = OUT / 'mutants'
    dm.mkdir(exist_ok=True)
    base_rt = to_v2(cert, force_rename_to=True)
    base_off = to_v2(cert)
    muts = {}

    def mut(name, c2):
        p = write_v2(dm, name, raw, c2)
        muts[name] = timed(VC2.verify, p)[:2]
    mut('control_rename_to', base_rt)
    mut('control_offset', base_off)
    c = json.loads(json.dumps(base_rt))
    rt = c['holes'][1]['rename_to']
    rt[-1], rt[-2] = rt[-2], rt[-1]
    mut('swapped_targets', c)
    c = json.loads(json.dumps(base_rt))
    rt = c['holes'][1]['rename_to']
    rt[-1] = rt[-2]
    mut('non_injective', c)
    c = json.loads(json.dumps(base_off))
    c['holes'][1]['aux_offset'] += 1
    mut('offset_plus_one', c)
    c = json.loads(json.dumps(base_rt))
    c['holes'][1]['rename_to'][-1] = 10 ** 6
    mut('target_outside_source', c)
    s = dict(n=len(rows), v1_verified=sum(r['v1_verified'] for r in rows), v2_verified=sum(r['v2_verified'] for r in rows),
             bytes_v1=sum(r['v1_bytes'] for r in rows), bytes_v2=sum(r['v2_bytes'] for r in rows),
             cpu_v1=round(sum(r['v1_cpu'] for r in rows), 1), cpu_v2=round(sum(r['v2_cpu'] for r in rows), 1),
             mutants={k: dict(verified=v[0], reason=v[1]) for k, v in muts.items()})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
