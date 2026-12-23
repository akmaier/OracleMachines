"""M23-08: the six name-only proof files (AH3 02186 / 03201 / 03231, AI3 02189 / 02235 shuffle_1, AJ3 02188 v36)
reconciled with their producer records, each read at its own pin. Nothing is regenerated, solved or timed.
Pins: AG1 7efa77aa1 (ledger.jsonl), AH3 6d4060ffc, AI3 b1f6065e0, AJ3 13abc9407 (the commits that added each result).
Per producer, at its pin:
  code     the module source (git show <pin>:...) parsed with ast: assert statements that compare a sha256 with AG1's
           ledger (code assertions: they held when the run passed them, nothing was logged), the files it writes
           (.rup.gz, .cnf) and the fields of the result rows it logs;
  logs     run.jsonl at the pin: per row the id, configuration, result and proof line count; any field that carries a
           digest of the source or of the proof;
  ledger   AG1's ledger at its pin: id -> sha256 and the source path it names (a scratch path on the producer host).
Per proof file, in the clean tree at this row's base (git ls-tree / git show, never the working tree): present or
absent; the sha256 of the .gz blob and of its decompressed bytes; decompressed line count against the logged 'lines';
well-formedness (every line ends in 0, the last line is the empty clause). For every logged UNSAT row: whether a proof
file with its name exists at the pin and at the base; for every source: whether a .cnf for it is tracked, and whether
the ledger digest appears in any tracked text. Host-only bytes (the ledger's scratch paths) are hashed when present and
reported apart; they are not evidence of the checkout.
Output: experiments/results/m23-08-name-only-proofs/proofs.json.
Run from the repository root: python3 -m experiments.claude_m23_08_name_only_proofs
Written by Opus (Claude Opus 5.5) for todo.md task M23-08.
"""
import ast
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess

OUT = Path('experiments/results/m23-08-name-only-proofs')
BASE = '201eab4cb'
AG1 = ('7efa77aa1', 'experiments/results/ag1-complement-ledger/ledger.jsonl')
PRODUCERS = [
    dict(task='AH3', pin='6d4060ffc', module='experiments/claude_ah3_checked_refutations.py', dir='experiments/results/ah3-checked-refutations'),
    dict(task='AI3', pin='b1f6065e0', module='experiments/claude_ai3_offline_refutations.py', dir='experiments/results/ai3-offline-refutations'),
    dict(task='AJ3', pin='13abc9407', module='experiments/claude_aj3_random_250_1.py', dir='experiments/results/aj3-random-250-1'),
]
FILES = ['ah3-checked-refutations/02186.rup.gz', 'ah3-checked-refutations/03201.rup.gz', 'ah3-checked-refutations/03231.rup.gz',
         'ai3-offline-refutations/02189_v89_shuffle_1.rup.gz', 'ai3-offline-refutations/02235_v89_shuffle_1.rup.gz',
         'aj3-random-250-1/02188_v36.rup.gz']


def git(*a, binary=False, check=True):
    p = subprocess.run(['git', *a], capture_output=True, text=not binary)
    if check and p.returncode:
        raise RuntimeError(p.stderr)
    return p


def show(pin, path, binary=False):
    p = git('show', f'{pin}:{path}', binary=binary, check=False)
    return p.stdout if p.returncode == 0 else None


def code_facts(src):
    tree = ast.parse(src)
    asserts = [dict(line=n.lineno, text=ast.unparse(n)) for n in ast.walk(tree) if isinstance(n, ast.Assert) and 'sha256' in ast.unparse(n)]
    writes = sorted({ast.unparse(n)[:160] for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                     and n.func.attr in ('write_bytes', 'write_text') and ('rup' in ast.unparse(n) or 'cnf' in ast.unparse(n))})
    ledger_reads = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and 'ag1-complement-ledger' in n.value]
    return dict(sha256_assertions=asserts, proof_or_source_writes=writes, ag1_ledger_read_at_lines=ledger_reads)


def main():
    led = {json.loads(l)['id']: json.loads(l) for l in show(*AG1).splitlines()}
    producers, logged_unsat = [], []
    for p in PRODUCERS:
        src = show(p['pin'], p['module'])
        rows = [json.loads(l) for l in show(p['pin'], p['dir'] + '/run.jsonl').splitlines()]
        digest_fields = sorted({k for r in rows for k, v in r.items() if 'sha' in k.lower() or (isinstance(v, str) and len(v) == 64)})
        tracked = git('ls-tree', '-r', '--name-only', p['pin'], p['dir']).stdout.split()
        producers.append(dict(task=p['task'], pin=p['pin'], module=p['module'], code=code_facts(src),
                              logged_rows=len(rows), logged_results=dict(Counter(r['result'] for r in rows)),
                              logged_digest_fields=digest_fields, tracked_at_pin=[t.split('/')[-1] for t in tracked]))
        for r in rows:
            if r['result'] == 'UNSAT':
                name = f"{r['id']}.rup.gz" if 'config' not in r else f"{r['id']}_{r['config'].replace(':', '_')}.rup.gz"
                logged_unsat.append(dict(task=p['task'], id=r['id'], config=r.get('config'), lines=r['lines'], file=name,
                                         at_pin=f"{p['dir']}/{name}" in tracked,
                                         at_base=git('cat-file', '-e', f"{BASE}:{p['dir']}/{name}", check=False).returncode == 0,
                                         ref=r.get('ref'), arr=r.get('arr')))
    files = []
    for f in FILES:
        path = f'experiments/results/{f}'
        gz = show(BASE, path, binary=True)
        sid = f.split('/')[-1].split('_')[0].split('.')[0]
        task = next(p['task'] for p in PRODUCERS if p['dir'].endswith(f.split('/')[0]))
        row = next((u for u in logged_unsat if u['task'] == task and u['file'] == f.split('/')[-1]), None)
        e = dict(file=path, task=task, id=sid, present_at_base=gz is not None)
        if gz is not None:
            raw = gzip.decompress(gz)
            lines = raw.decode().splitlines()
            e.update(gz_sha256=sha256(gz).hexdigest(), proof_sha256=sha256(raw).hexdigest(), lines=len(lines),
                     logged_lines=row['lines'] if row else None, lines_match_log=bool(row) and len(lines) == row['lines'],
                     well_formed=all(l.split() and l.split()[-1] == '0' for l in lines), ends_with_empty_clause=lines[-1].strip() == '0',
                     logged_checkers=dict(ref=row['ref'], arr=row['arr']) if row else None)
        e['ledger'] = dict(sha256=led[sid]['sha256'], name=led[sid]['name'], path=led[sid]['path'])
        hp = Path(led[sid]['path'])
        e['host_only_source'] = dict(present=hp.is_file(), sha256_matches_ledger=hp.is_file() and sha256(hp.read_bytes()).hexdigest() == led[sid]['sha256'])
        files.append(e)
    # where do the ledger digests occur in tracked text at the base?
    sids = sorted({f['id'] for f in files})
    pat = '|'.join(led[s]['sha256'] for s in sids)
    hits = git('grep', '-l', '-E', pat, BASE, check=False).stdout.split()
    occ = {s: sorted(h.split(':', 1)[1] for h in hits if led[s]['sha256'] in (show(BASE, h.split(':', 1)[1]) or '')) for s in sids}
    cnf_paths = [x for x in git('ls-tree', '-r', '--name-only', BASE).stdout.split() if any(x.endswith(f'/{s}.cnf') for s in sids)]
    for e in files:
        e['ledger_digest_in_tracked_text'] = occ[e['id']]
        e['tracked_cnf_named_by_id'] = [x for x in cnf_paths if x.endswith(f"/{e['id']}.cnf")]
    summ = dict(
        base=BASE, files=len(files), present_at_base=sum(f['present_at_base'] for f in files),
        lines_match_log=sum(f.get('lines_match_log', False) for f in files), well_formed=sum(f.get('well_formed', False) and f.get('ends_with_empty_clause', False) for f in files),
        logged_digest_fields={p['task']: p['logged_digest_fields'] for p in producers},
        code_sha256_assertions={p['task']: [a['text'] for a in p['code']['sha256_assertions']] for p in producers},
        logged_unsat_rows=len(logged_unsat), logged_unsat_with_file_at_base=sum(u['at_base'] for u in logged_unsat),
        logged_unsat_without_file=[dict(task=u['task'], id=u['id'], config=u['config'], lines=u['lines']) for u in logged_unsat if not u['at_base']],
        source_bytes_in_clean_checkout=sum(bool(f['tracked_cnf_named_by_id']) for f in files),
        ledger_digest_in_tracked_text={f['id']: len(f['ledger_digest_in_tracked_text']) for f in files},
        host_only_sources_matching_ledger=sum(f['host_only_source']['sha256_matches_ledger'] for f in files))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'proofs.json').write_text(json.dumps(dict(summary=summ, producers=producers, logged_unsat=logged_unsat, files=files), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
