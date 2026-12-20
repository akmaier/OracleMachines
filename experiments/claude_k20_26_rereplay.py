"""v7k53 harness fix (after the run): the first replay used verifier v26 for every certificate, but v26's delegation chain
does not reach v11's formats (oracle-cert-7 transcript_modq: 'unknown format'), so v7k52's transcript certificates were
counted as replay failures. This re-replays every certified call of the targets and of the AQ6 run from the files the
run left, with a dispatcher: oracle-cert-26 -> verify_certificate_v26.py, anything else -> verify_certificate_v11.py,
models -> verify_model (K20-22's helper, checker CPU recorded). The worker results are unchanged.
Run from the repository root: python3 -m experiments.claude_k20_26_rereplay WORK AQ6_WORK
Written by Opus (Claude Opus 5.5) for the v7k53 follow-up of todo.md task K20-16.
"""
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/k20-26-v7k53')


def disp(certs, tag):
    import experiments.claude_k20_22_replay_cpu as K22
    c = Path(certs) / f'{tag}.cert.json'
    ver = 'verifier/verify_certificate_v26.py' if c.exists() and json.loads(c.read_text()).get('format') == 'oracle-cert-26' else 'verifier/verify_certificate_v11.py'
    v, cpu, _ = K22.replay(certs, tag, verifier=ver)
    return v, cpu, ver.split('_')[-1][:-3]


def main(work, aq6_work):
    sys.path.insert(0, 'verifier')
    t = json.loads((OUT / 'targets.json').read_text())
    for r in t['rows']:
        for a in ('v7k53', 'v7k52'):
            if r[a]['result'] == 'certified':
                r[a]['replay'], r[a]['checker_cpu'], r[a]['checker'] = disp(Path(work) / 'certs', f"{r['name']}__{a}")
    ok = lambda x: x['result'] == 'certified' and str(x.get('replay', '')).endswith('ok')
    t['decided'] = {a: sum(ok(r[a]) for r in t['rows']) for a in ('v7k53', 'v7k52')}
    t['note'] = 'replays redone after the run with the v26 / v11 dispatcher (claude_k20_26_rereplay.py)'
    (OUT / 'targets.json').write_text(json.dumps(t, indent=1))
    print('targets', t['decided'])
    rows = [json.loads(l) for l in open(OUT / 'aq6' / 'run.jsonl')]
    certs = Path(aq6_work) / 'certs'
    fixed = 0
    for r in rows:
        for a in ('v7k53', 'v7k52'):
            x = r.get(a)
            if isinstance(x, dict) and x.get('result') == 'certified':
                tag = next((p.name[:-len('.cert.json')] for p in certs.glob(f"*{r.get('name', '')}*{a}*.cert.json")), None)
                tag = tag or next((p.name[:-len('.model.json')] for p in certs.glob(f"*{r.get('name', '')}*{a}*.model.json")), None)
                if tag:
                    v, cpu, ver = disp(certs, tag)
                    if v != x.get('replay'):
                        fixed += 1
                    x['replay'], x['checker_cpu'], x['checker'] = v, cpu, ver
    (OUT / 'aq6' / 'run_rereplay.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    dec = {a: len({r['name'] for r in rows if isinstance(r.get(a), dict) and ok(r[a])}) for a in ('v7k53', 'v7k52')}
    print('aq6 changed replays', fixed, 'sources decided in any call', dec)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
