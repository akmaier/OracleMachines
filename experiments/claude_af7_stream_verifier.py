"""AF7: equivalence and cost of verifier/verify_ordering_stream.py (fast accept path, else v10) against verifier v10.

Certificates: every oracle-cert-8 / -10 ordering certificate (relabelled oracle-cert-10: same conditions) found under the scratch work directories given (with its .cnf),
plus a fresh certificate (AE11's route) for every ordering source of X253, AC5's generated set and AD2's decoy, plus
mutations of the n = 52 certificate and source: two entries swapped, one entry negated, one entry replaced by another
entry's variable, one transitivity clause deleted from the source, an inner-zero line, CRLF line endings, and a line
without its terminating 0 put before a required clause. Each certificate is verified by both CLIs in separate processes;
CPU is the child's user + system time. Equivalence = identical ACCEPT / REJECT on every certificate.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_af7_stream_verifier WORK X253WORK AC5WORK AD2WORK SCRATCHDIR...
Written by Opus (Claude Opus 5.5) for todo.md task AF7.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

OUT = Path('experiments/results/af7-stream-verifier')


def cli(verifier, cert):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, verifier, str(cert)], capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return pr.stdout.strip().split(':')[0] or f'crash {pr.stderr[-120:]}', round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 2)


def write(d, name, raw, cert):
    (d / f'{name}.cnf').write_bytes(raw)
    cert = dict(cert, cnf_sha256=hashlib.sha256(raw).hexdigest())
    (d / f'{name}.cert.json').write_text(json.dumps(cert))
    return d / f'{name}.cert.json'


def mutations(d, raw, cert):
    import re
    out = []
    lit = cert['lit']
    c = json.loads(json.dumps(cert)); c['lit'][1][2], c['lit'][2][1] = c['lit'][2][1], c['lit'][1][2]
    out.append(('swap', write(d, 'm_swap', raw, c)))
    c = json.loads(json.dumps(cert)); c['lit'][3][4] = -c['lit'][3][4]
    out.append(('negate', write(d, 'm_negate', raw, c)))
    c = json.loads(json.dumps(cert)); c['lit'][5][6] = c['lit'][7][8]
    out.append(('repeated_var', write(d, 'm_repeat', raw, c)))
    a, b, cc = -lit[0][1], -lit[1][2], lit[0][2]
    target = {a, b, cc}
    lines = raw.split(b'\n')
    k = next(i for i, ln in enumerate(lines) if ln and ln[:1] not in b'cp' and set(map(int, ln.split()[:-1])) == target)
    out.append(('drop_transitivity', write(d, 'm_drop', b'\n'.join(lines[:k] + lines[k + 1:]), cert)))
    out.append(('inner_zero', write(d, 'm_inner0', b'\n'.join(lines[:k] + [lines[k][:-2] + b' 0 ' + lines[k][:-2] + b' 0'] + lines[k + 1:]), cert)))
    out.append(('crlf', write(d, 'm_crlf', raw.replace(b'\n', b'\r\n'), cert)))
    out.append(('unterminated_before', write(d, 'm_unterm', b'\n'.join(lines[:k] + [b'%d %d' % (lit[9][10], lit[11][12])] + lines[k:]), cert)))
    return out


def main(work, x253, ac5, ad2, *scratch):
    import experiments.claude_ae11_streaming_ordering as AE11
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    certs = []
    for sd in scratch:
        for p in sorted(Path(sd).rglob('*.cert.json')):
            try:
                c = json.loads(p.read_text())
            except Exception:
                continue
            src = p.with_name(p.name[:-10] + '.cnf')
            if c.get('format') in ('oracle-cert-8', 'oracle-cert-10') and c.get('kind') == 'ordering' and src.exists():
                # oracle-cert-8 ordering certificates carry the same conditions v10 checks: relabelled as oracle-cert-10
                nm = 'found_' + p.parent.name + '_' + p.name[:-10]
                certs.append(('found:' + p.parent.name + '/' + p.name[:-10], write(d, nm, src.read_bytes(), dict(c, format='oracle-cert-10'))))
    srcs = sorted(Path(x253, 'src').glob('ordering__*.cnf')) + sorted(Path(ac5, 'gen').glob('*.cnf')) + [Path(ad2, 'decoy_155_restored.cnf')]
    base52 = None
    for f in srcs:
        raw = f.read_bytes()
        cert, _ = AE11.route(raw)
        if cert:
            certs.append(('fresh:' + f.stem, write(d, f.stem, raw, cert)))
            if f.stem == 'ordering__52_renamed':
                base52 = (raw, cert)
        else:
            certs.append(('fresh:' + f.stem, None))
    if base52 is None:                                  # AE11's route reads only long lines (n = 52 is below them):
        p = next(p for k, p in certs if p is not None and p.name.endswith('ordering__52_renamed.cert.json'))   # the union's own cert
        base52 = (p.with_name(p.name[:-10] + '.cnf').read_bytes(), json.loads(p.read_text()))
    certs += [('mut:' + k, p) for k, p in mutations(d, *base52)]
    rows = []
    load0 = os.getloadavg()
    for name, p in certs:
        if p is None:
            rows.append(dict(name=name, cert=None))
            continue
        c = json.loads(p.read_text())
        v10, t10 = cli('verifier/verify_certificate_v10.py', p)
        vs, ts = cli('verifier/verify_ordering_stream.py', p)
        sys.path.insert(0, 'verifier')
        import verify_ordering_stream as VS
        fast, why = VS.fast_accept(p.with_name(p.name[:-10] + '.cnf').read_bytes(), c)
        rows.append(dict(name=name, n=c.get('n'), mb=round(p.with_name(p.name[:-10] + '.cnf').stat().st_size / 1e6, 1),
                         v10=v10, v10_cpu=t10, stream=vs, stream_cpu=ts, fast_path=bool(fast), fast_refusal=why, same=(v10 == vs)))
        print(json.dumps(rows[-1]), flush=True)
    s = dict(n=len([r for r in rows if r.get('cert', 1) is not None]), all_same=all(r['same'] for r in rows if 'same' in r),
             accepted=sum(r.get('v10') == 'ACCEPT' for r in rows), rejected=sum(r.get('v10') == 'REJECT' for r in rows),
             fast_path=sum(r.get('fast_path', False) for r in rows), no_cert=[r['name'] for r in rows if r.get('cert', 1) is None],
             load=[load0, os.getloadavg()])
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
