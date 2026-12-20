"""W20-06: the streaming hinted checker v23 (new; v13_hints' acceptance, compact clause store, proof lines streamed) on
the merged Mycielski certificates with V20-07's constructive hints.
Per Mi (sources as U19-11.source(i)): the certificate generated in memory by V20-07.certificate, written as
oracle-cert-23 (header with defs + a JSON-lines file of [clause, hints]); the generator process then exits, and v23 runs
in a separate process under /usr/bin/time -l (user / sys / wall, max RSS). Compared with V20-07 / V20-08's in-process
v13_hints check (M9: 10.96 s at 1,466 MB for generation + check; M10: 47.2 s at 5,413 MB).
Mutations (on M6): a hint dropped from a middle line, a literal of a middle line negated, the empty clause removed,
a hint id beyond the current line, a lines_file outside the directory -- all must be rejected; the valid one accepted.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_06_stream_hinted WORK I [I ...]
Written by Opus (Claude Opus 5.5) for todo.md task W20-06.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/w20-06-stream-hinted')


def write(i, work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_u19_11_m9 as U11
    import experiments.claude_v20_07_constructive_hints as V07
    n, E, b, adj, rec, why = U11.source(i)
    raw = AC17.dimacs(b)
    defs, hp = V07.certificate(b, rec, adj, max(abs(l) for c in b for l in c))
    name = f'm{i}'
    (work / f'{name}.cnf').write_bytes(raw)
    with open(work / f'{name}.lines.jsonl', 'w') as f:
        for c, h in hp:
            f.write(json.dumps([c, h]) + '\n')
    (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-23', kind='extended_lrat_stream',
                                                             cnf_sha256=hashlib.sha256(raw).hexdigest(), defs=defs, lines_file=f'{name}.lines.jsonl')))
    print(json.dumps(dict(i=i, lines=len(hp), defs=len(defs), bytes=(work / f'{name}.lines.jsonl').stat().st_size)), flush=True)


def check(cert):
    t = time.time()
    r = subprocess.run(['/usr/bin/time', '-l', sys.executable, 'verifier/verify_certificate_v23.py', str(cert)], capture_output=True, text=True)
    info = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else dict(verified=False, reason=r.stderr[-200:])
    tl = next((x for x in r.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in r.stderr.splitlines() if 'maximum resident set size' in x), None)
    return dict(verified=info.get('verified'), reason=info.get('reason'), user=tl and float(tl[2]), real=tl and float(tl[0]),
                max_rss_mb=rss and round(rss / 2 ** 20), wall=round(time.time() - t, 1))


def mutations(work):
    name = 'm6'
    lines = (work / f'{name}.lines.jsonl').read_text().splitlines()
    hdr = json.loads((work / f'{name}.cert.json').read_text())
    mid = len(lines) // 2
    out = {}

    def variant(tag, ls, lf=None):
        (work / f'mut_{tag}.cnf').write_bytes((work / f'{name}.cnf').read_bytes())
        (work / f'mut_{tag}.lines.jsonl').write_text('\n'.join(ls) + '\n')
        (work / f'mut_{tag}.cert.json').write_text(json.dumps(dict(hdr, lines_file=lf or f'mut_{tag}.lines.jsonl')))
        out[tag] = check(work / f'mut_{tag}.cert.json')
    c, h = json.loads(lines[mid])
    variant('hint dropped', lines[:mid] + [json.dumps([c, h[:-1]])] + lines[mid + 1:])
    variant('literal negated', lines[:mid] + [json.dumps([[-c[0]] + c[1:], h])] + lines[mid + 1:])
    variant('empty clause removed', lines[:-1])
    nxt = len(lines) * 10 + 10 ** 7
    variant('hint id beyond', lines[:mid] + [json.dumps([c, h + [nxt]])] + lines[mid + 1:])
    variant('lines_file outside', lines, lf='../x.lines.jsonl')
    return out


def main(work, *specs):
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = json.loads((OUT / 'run.json').read_text()) if (OUT / 'run.json').exists() else {}
    for s in specs:
        i = int(s)
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_w20_06_stream_hinted', 'write', str(work), str(i)], capture_output=True, text=True)
        gen = json.loads(pr.stdout.strip().splitlines()[-1]) if pr.stdout.strip() else dict(error=pr.stderr[-300:])
        r = dict(gen, load=os.getloadavg(), v23=check(work / f'm{i}.cert.json'))
        if i == 6:
            r['mutations'] = mutations(work)
            r['mutations_ok'] = all(not m['verified'] for m in r['mutations'].values())
        res[f'M{i}'] = r
        print(json.dumps(r), flush=True)
        (OUT / 'run.json').write_text(json.dumps(res, indent=1))
        for q in work.glob(f'm{i}.lines.jsonl'):
            if i >= 9:
                q.unlink()


if __name__ == '__main__':
    if sys.argv[1] == 'write':
        write(int(sys.argv[3]), Path(sys.argv[2]))
    else:
        main(*sys.argv[1:])
