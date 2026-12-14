"""X207: a replay harness that knows verifier v8 (AA18.replay unchanged), and a re-replay of X201's and X202's artifacts.

X202: AA18.replay (frozen in panel protocols since X188) re-verifies certificates with verifier v7; v7 delegates formats
it does not know to v6, which rejects oracle-cert-8 as 'unknown format' without checking it, so v7k12's v8 ordering
certificates counted as replay failures although v8 accepts them.
replay(certs, name): certificate -> verifier/verify_certificate_v8.py (v8 checks oracle-cert-8 and delegates every other
format to v7 -> v6 -> ..., so on all older formats its verdict is v7's by construction); model -> verify_model; each in
a separate process, as AA18.replay.
Measured:
  every artifact stored by X201's W6 run (both arms) and by X202's panel (both arms): replay under v8, and for the
  oracle-cert-8 artifacts also under v7 (AA18's verdict)
  X192's tamper suite (accept_and_tamper) re-run: every tamper still rejected, every honest certificate accepted
  X202's frozen rule re-evaluated with this replay (post hoc: the frozen protocol named AA18.replay)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x207_replay_v8 run X201WORK X202WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task X207.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x207-replay-v8')


def replay(certs, name, verifier='verifier/verify_certificate_v8.py'):
    """Re-verify an arm's artifact for `name` in a separate process: certificates by `verifier` (v8 by default),
    models by verify_model."""
    certs = Path(certs)
    c = certs / f'{name}.cert.json'
    m = certs / f'{name}.model.json'
    if c.exists():
        pr = subprocess.run([sys.executable, verifier, str(c)], capture_output=True, text=True)
        return 'cert:' + ('ok' if pr.returncode == 0 else 'FAIL ' + pr.stdout.strip()[:80])
    if m.exists():
        pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, why = VM.verify(sys.argv[1]); print(why); sys.exit(0 if ok else 1)', str(m)],
                            capture_output=True, text=True)
        return 'model:' + ('ok' if pr.returncode == 0 else 'FAIL ' + pr.stdout.strip()[:80])
    return 'missing'


def run(x201work, x202work, work):
    import experiments.claude_x192_ordering_kind as X192
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for tag, d in (('x201_w6', Path(x201work) / 'certs'), ('x202', Path(x202work) / 'certs')):
        names = sorted({p.name[:-len('.cert.json')] for p in d.glob('*.cert.json')} | {p.name[:-len('.model.json')] for p in d.glob('*.model.json')})
        jobs += [(tag, d, n) for n in names]

    def go(j):
        tag, d, n = j
        fmt = None
        c = d / f'{n}.cert.json'
        if c.exists():
            fmt = json.loads(c.read_text()).get('format')
        r = dict(set=tag, name=n, format=fmt or 'model', v8=replay(d, n))
        if fmt == 'oracle-cert-8':
            r['v7'] = replay(d, n, 'verifier/verify_certificate_v7.py')
        return r
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(go, jobs))
    (OUT / 'replay.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda s: str(s).endswith('ok')
    summ = {}
    for tag in ('x201_w6', 'x202'):
        g = [r for r in rows if r['set'] == tag]
        summ[tag] = dict(artifacts=len(g), by_format={f: dict(n=sum(r['format'] == f for r in g), v8_ok=sum(ok(r['v8']) for r in g if r['format'] == f),
                                                              v7_ok=sum(ok(r.get('v7')) for r in g if r['format'] == f) if f == 'oracle-cert-8' else None)
                                                       for f in sorted({r['format'] for r in g})},
                         v8_failures=[(r['name'], r['v8']) for r in g if not ok(r['v8'])])
    d = Path(work) / 'tamper'
    d.mkdir(parents=True, exist_ok=True)
    acc, tam = X192.accept_and_tamper(d)
    summ['x192_tamper_suite'] = dict(honest=len(acc), accepted=sum(r.get('accepted', False) for r in acc), tampers=len(tam), rejected=sum(r['rejected'] for r in tam))
    x202 = json.loads(Path('experiments/results/x202-heldout3/run.json').read_text())
    still = [f for f in x202['replay_failures'] if not any(ok(r['v8']) for r in rows if r['set'] == 'x202' and r['name'] == f'{f[0]}__{f[1]}')]
    summ['x202_rule_post_hoc'] = dict(candidate_only=x202['total']['candidate_only'], comparator_only=x202['total']['comparator_only'], wrong=x202['wrong'],
                                      rejected_or_error=x202['rejected_or_error'], replay_failures_v8=len(still) + len(summ['x202']['v8_failures']),
                                      met=x202['total']['candidate_only'] > 0 and x202['total']['comparator_only'] == 0 and not any(x202['wrong'].values())
                                      and not any(x202['rejected_or_error'].values()) and not still and not summ['x202']['v8_failures'])
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    run(*sys.argv[2:5])
