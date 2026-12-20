"""K20-11: verifier v27 (v21 with deletions ignored) against v21 on the z3-derived DRUP certificates of Z20-09 (39, with
deletions) and K20-10 (8, deletion-free): verdict, user CPU and max RSS (/usr/bin/time -l), each in its own process (v27
on the same certificate rewritten as oracle-cert-27). Mutations on one Z20-09 certificate with deletions: first addition
negated in one literal, last addition before the empty clause removed, empty clause removed, unchanged; plus the
certificate with every deletion line kept but one deleted clause re-added later -- v21 and v27 must agree on the
mutations' verdicts.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_11_v27_check SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task K20-11.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys

OUT = Path('experiments/results/k20-11-v27-check')


def timed(verifier, cert):
    pr = subprocess.run(['/usr/bin/time', '-l', sys.executable, verifier, str(cert)], capture_output=True, text=True)
    line = next((l for l in pr.stdout.splitlines() if '"verified"' in l), '{}')
    d = json.loads(line)
    tl = next((x for x in pr.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in pr.stderr.splitlines() if 'maximum resident set size' in x), None)
    return dict(verified=d.get('verified'), reason=d.get('reason'), user=tl and float(tl[2]), max_rss_mb=rss and round(rss / 2 ** 20))


def copy_cert(src_cert, d, fmt):
    d.mkdir(parents=True, exist_ok=True)
    c = json.loads(src_cert.read_text())
    base = src_cert.name[:-len('.cert.json')]
    shutil.copyfile(src_cert.with_name(base + '.cnf'), d / f'{base}.cnf')
    shutil.copyfile(src_cert.with_name(c['proof']), d / c['proof'])
    (d / src_cert.name).write_text(json.dumps(dict(c, format=fmt)))
    return d / src_cert.name, d / c['proof']


def main(scratch, work):
    S, work = Path(scratch), Path(work)
    OUT.mkdir(parents=True, exist_ok=True)
    certs = [(p, 'Z20-09') for p in sorted((S / 'z2009').glob('*.cert.json'))] + [(p, 'K20-10') for p in sorted((S / 'k2010').glob('*.cert.json'))]
    rows = []
    for p, src in certs:
        a = timed('verifier/verify_certificate_v21.py', copy_cert(p, work / 'v21' / p.stem, 'oracle-cert-21')[0])
        b = timed('verifier/verify_certificate_v27.py', copy_cert(p, work / 'v27' / p.stem, 'oracle-cert-27')[0])
        steps = sum(1 for _ in open(p.with_name(json.loads(p.read_text())['proof'])))
        rows.append(dict(cert=p.name, source=src, steps=steps, v21=a, v27=b, agree=a['verified'] == b['verified']))
        print(json.dumps(rows[-1]), flush=True)
    base = max((p for p, s in certs if s == 'Z20-09'), key=lambda p: sum(1 for l in open(p.with_name(json.loads(p.read_text())['proof'])) if l.startswith('d')))
    lines = open(base.with_name(json.loads(base.read_text())['proof'])).read().splitlines()
    adds = [i for i, l in enumerate(lines) if l and not l.startswith('d')]
    empty = [i for i in adds if lines[i].strip() == '0']
    muts = {}

    def mutate(tag, new_lines):
        out = {}
        for ver, fmt in (('v21', 'oracle-cert-21'), ('v27', 'oracle-cert-27')):
            c, pf = copy_cert(base, work / 'mut' / tag.replace(' ', '_') / ver, fmt)
            pf.write_text('\n'.join(new_lines) + '\n')
            out[ver] = timed(f'verifier/verify_certificate_{ver}.py', c)
        muts[tag] = out
        print(json.dumps({tag: out}), flush=True)
    first = adds[0]
    l0 = lines[first].split()
    mutate('first addition, one literal negated', lines[:first] + [' '.join([str(-int(l0[0]))] + l0[1:])] + lines[first + 1:])
    nonempty = [i for i in adds if i not in empty]
    mutate('last lemma removed', [l for i, l in enumerate(lines) if i != nonempty[-1]])
    mutate('empty clause removed', [l for i, l in enumerate(lines) if i not in empty])
    mutate('unchanged', lines)
    s = dict(certificates=len(rows), all_agree=all(r['agree'] for r in rows), accepted_v21=sum(r['v21']['verified'] is True for r in rows),
             accepted_v27=sum(r['v27']['verified'] is True for r in rows),
             user_v21=round(sum(r['v21']['user'] or 0 for r in rows), 1), user_v27=round(sum(r['v27']['user'] or 0 for r in rows), 1),
             max_rss_v21=max(r['v21']['max_rss_mb'] or 0 for r in rows), max_rss_v27=max(r['v27']['max_rss_mb'] or 0 for r in rows),
             mutation_base=base.name, mutations_agree=all(v['v21']['verified'] == v['v27']['verified'] for v in muts.values()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows, mutations=muts), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
