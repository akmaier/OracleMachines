"""A25-04: measured records after an abnormal exit, across the 480 positions of the eight timing logs.
Inputs (read only, pinned): N23-09's 282 qualifying positions and U24-02's 198 others (the 480); U24-01 (the K20-20
exit rows); each log at its commit and the code that wrote it (snippets asserted with git show).
  recording  per log: does the driver keep the worker's return code; what makes a row 'certified' (a final event,
             whatever the exit) and what makes it 'timeout' (AE6.call: no final event and a kill return code, which
             code not kept; D17-02's worker(): no final event, the return code never read);
  rows       per position: final event or not; exit as recorded (return code 0, a signal, a kill implied but its code
             not kept, or not examined); the answer verified by a separate replay or not; the final event's CPU;
  controls   K20-20 lines 5 and 22: a final event, then SIGXCPU (-24), certificates replayed ok, totals over 10 s;
  bound      for a final event with an unrecorded exit, a later SIGXCPU is not excluded by the record. The worker's
             10 s soft CPU limit means such a kill puts the worker alone at 10 s or more, so a qualifying fit
             (worker + checker <= 10 s) rests on the final event's CPU, read before the process ended.
             (The limit is the 10 s CPU clock; AE6 and AF12 set RLIMIT_CPU (10, 11).)
No producer, solver or checker is run.
Output: experiments/results/a25-04-abnormal-exit/exits.json
Run from the repository root: python3 -m experiments.claude_a25_04_abnormal_exit
Written by Opus (Claude Opus 5.5) for todo.md task A25-04.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from experiments.claude_a25_02_record_links import get

R = Path('experiments/results')
OUT = R / 'a25-04-abnormal-exit'
PINS = {'n23-09-timing-records/records.json': 'f89c27ffecef3d455d25ddba06a8d67892f08a0c746e40131418216446f24657',
        'u24-02-log-scope/scope.json': 'f13af034dbe80dea2324c3fdd59b1ae5368b0b5f4eea035e0fb5ce5f134a5b44',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d'}
AE6_SNIPS = ["fin = next((e for e in ev if 'final' in e), None)",
             "if fin:\n        return dict(result=fin['final']",
             "to = pr.returncode in (-24, -9, 152, 137)",
             "return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None"]
# log -> (commit of the log, module, snippets showing how the call was made, recording)
LOGS = {
    'd17-01-ag1-repeats/runs.jsonl': ('13f524a01', 'claude_d17_01_ag1_repeats', ['r = AE6.call(ARMS[a], src, certs, nm)'], 'AE6.call'),
    'r19-02-low-load/runs.jsonl': ('19d14586c', 'claude_r19_02_low_load', ['orig = AE6.call', 'AE6.call = gated', 'D.main(work)'], 'AE6.call'),
    't19-15-23/run.json': ('ad0395385', 'claude_t19_15_23', ['r = AE6.call(MOD[arm], src, certs, tag)'], 'AE6.call'),
    'k20-21-r1908-fresh/run.json': ('da8e5cc9f', 'claude_k20_21_r1908_fresh', ["r = K22.call('experiments.claude_x257_cdcl_first', src, work, tag)"], 'AE6.call'),
    'k20-22-replay-cpu/run.json': ('e990a4ff9', 'claude_k20_22_replay_cpu', ['r = AE6.call(mod, src, certs, tag)',
                                                                          "r = call(R1901[a], src, certs, f'd9748eb3__{a}__{rnd}')",
                                                                          "r = call('experiments.claude_x257_cdcl_first', S / 'w6' / 'src' / f'{i}.cnf', certs, i)"], 'AE6.call'),
    'd17-02-budget/runs.jsonl': ('e98aae10d', 'claude_d17_02_budget', ["fin = next((e for e in ev if 'final' in e), None)\n    return ev, fin",
                                                                       "result=fin['final'] if fin else 'timeout'"], 'D17-02 worker()'),
    's19-02-quiet/runs.jsonl': ('ce3bc2e98', 'claude_d17_02_budget', ["fin = next((e for e in ev if 'final' in e), None)\n    return ev, fin",
                                                                      "result=fin['final'] if fin else 'timeout'"], 'D17-02 worker()'),
    'k20-20-exit-records/runs.jsonl': ('04466ac3d', 'claude_k20_20_exit_records', [
        "rc = pr.returncode",
        "cls = 'final' if fin else ('deadline' if rc in (-24, -9, 152, 137) else 'error')",
        "ex = dict(returncode=rc, signal=-rc if rc < 0 else None",
        "result=fin['final'] if fin else ex['cls'], exit=ex"], 'K20-20 worker() with exit record'),
}
_cache = {}


def js(p):
    b = (R / p).read_bytes()
    assert sha256(b).hexdigest() == PINS[p], p
    return json.loads(b)


def show(rev, path):
    return subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True, text=True, check=True).stdout


def record(pos):
    f, rest = pos.split(' ', 1)
    if f not in _cache:
        _cache[f] = (R / f).read_bytes()
    if rest.startswith('line '):
        _, n, path = rest.split(' ', 2)
        return get(json.loads(_cache[f].splitlines()[int(n) - 1]), path)
    return get(json.loads(_cache[f]), rest)


def main():
    # the code at each log's commit
    recording = {}
    for log, (rev, mod, snips, how) in LOGS.items():
        assert subprocess.run(['git', 'log', '-1', '--format=%h', '--', f'{R}/{log}'], capture_output=True, text=True,
                              check=True).stdout.strip() == rev, log
        code = show(rev, f'experiments/{mod}.py')
        assert all(s in code for s in snips), (log, [s for s in snips if s not in code])
        if how == 'AE6.call':
            ae6 = show(rev, 'experiments/claude_ae6_v7k25a.py')
            assert all(s in ae6 for s in AE6_SNIPS), log
        if how != 'K20-20 worker() with exit record':
            # no worker return code is stored (K20-22's 'pr.returncode == 0' is its checker's)
            assert 'returncode=' not in code and "['returncode']" not in code, log
        recording[log] = dict(commit=rev, module=f'experiments/{mod}.py', call=how, return_code_kept=how.startswith('K20-20'),
                              certified_when='a final event was printed, whatever the exit',
                              timeout_when={'AE6.call': 'no final event and return code -24 / -9 / 152 / 137 (the code is not kept)',
                                            'D17-02 worker()': 'no final event; the return code is never read',
                                            'K20-20 worker() with exit record': 'no final event: deadline (-24 / -9 / 152 / 137) or error, with the code kept'}[how])

    n9 = js('n23-09-timing-records/records.json')['records']
    fit = [e['at'] for e in n9 if e['fit']]
    other = [p['position'] for p in js('u24-02-log-scope/scope.json')['positions']]
    assert len(fit) == 282 and len(other) == 198 and not set(fit) & set(other)
    fitset = set(fit)

    rows = []
    for pos in sorted(fit + other):
        f = pos.split(' ')[0]
        r = record(pos)
        how = LOGS[f][3]
        res = r['result']
        final = res not in ('timeout', 'deadline', 'error')
        if 'exit' in r:
            rc = r['exit']['returncode']
            assert (r['exit']['cls'] == 'final') == final
            exit_ = 'return code 0' if rc == 0 else f'signal {-rc}' if rc < 0 else f'return code {rc}'
        elif how == 'AE6.call':
            exit_ = 'not recorded' if final else 'kill implied (code not kept)'
            assert final or (r['cpu'] == 10.0 and r.get('stderr') is None), pos
        else:
            exit_ = 'not recorded' if final else 'not examined'
        cpu = r.get('worker_cpu', r.get('cpu')) if final else None
        rep = r.get('replay')
        rows.append(dict(position=pos, log=f, final_event=final, result=res, exit=exit_,
                         verified=bool(rep and str(rep).endswith('ok')), replay=rep,
                         final_cpu=None if cpu is None else str(Decimal(str(cpu))), qualifying=pos in fitset))
    assert len(rows) == 480

    cross = Counter((x['final_event'], x['exit'], x['verified']) for x in rows)
    by_log = defaultdict(Counter)
    for x in rows:
        by_log[x['log']][f"{'final' if x['final_event'] else 'no final'} / {x['exit']}"] += 1
    # every final event in these logs carries a certified answer that a separate replay accepted
    assert all(x['result'] == 'certified' and x['verified'] for x in rows if x['final_event'])
    assert not any(x['verified'] for x in rows if not x['final_event'])

    # K20-20 controls
    k = {int(x['position'].split(' ')[2]): x for x in rows if x['log'] == 'k20-20-exit-records/runs.jsonl'}
    assert len(k) == 38
    after = {n: x for n, x in k.items() if x['final_event'] and x['exit'] != 'return code 0'}
    assert set(after) == {5, 22} and all(x['exit'] == 'signal 24' and x['verified'] and not x['qualifying'] for x in after.values())
    u01 = {r['line']: r for r in js('u24-01-02830-check/check.json')['rows']}
    ctrl = {n: dict(id=u01[n]['id'], arm=u01[n]['arm'], final_cpu=k[n]['final_cpu'], total=str(u01[n]['total_cpu']),
                    exit=k[n]['exit'], replay=k[n]['replay']) for n in (5, 22)}
    assert [ctrl[5]['total'], ctrl[22]['total']] == ['12.933', '11.708']
    k_final = sorted((Decimal(x['final_cpu']), x['exit']) for x in k.values() if x['final_event'])
    clean = [c for c, e in k_final if e == 'return code 0']
    killed = [c for c, e in k_final if e != 'return code 0']
    assert max(clean) < min(killed)

    # qualifying positions: exit known or not, and their final-event CPU relative to the K20-20 readings
    q = [x for x in rows if x['qualifying']]
    q_exit = Counter(x['exit'] for x in q)
    assert q_exit == {'not recorded': 277, 'return code 0': 5}
    unknown = [Decimal(x['final_cpu']) for x in q if x['exit'] == 'not recorded']
    band = dict(max_final_cpu=str(max(unknown)),
                at_or_above_lowest_killed=sum(c >= min(killed) for c in unknown),
                at_or_above_highest_clean=sum(c >= max(clean) for c in unknown),
                positions_at_or_above_highest_clean=[(x['position'], x['final_cpu']) for x in q if x['exit'] == 'not recorded'
                                                     and Decimal(x['final_cpu']) >= max(clean)],
                at_or_above_9=sum(c >= 9 for c in unknown))
    # all final events with an unrecorded exit, any budget
    nf = [x for x in rows if x['final_event'] and x['exit'] == 'not recorded']
    nf_band = dict(n=len(nf), qualifying=sum(x['qualifying'] for x in nf),
                   at_or_above_lowest_killed=[x['position'] for x in nf if Decimal(x['final_cpu']) >= min(killed)])

    out = dict(
        recording=recording,
        positions=dict(total=len(rows), qualifying=len(q),
                       cross=[dict(final_event=a, exit=b, verified=c, n=n) for (a, b, c), n in sorted(cross.items())],
                       by_log={k_: dict(v) for k_, v in sorted(by_log.items())}),
        k20_20=dict(final_events=dict(return_code_0=len(clean), sigxcpu_after_final=len(killed)),
                    signals_total=sum(1 for x in k.values() if x['exit'].startswith('signal')),
                    final_cpu_return_code_0=[str(c) for c in clean], final_cpu_sigxcpu=[str(c) for c in killed],
                    controls=ctrl),
        qualifying=dict(exit=dict(q_exit), unrecorded_band=band),
        final_events_unrecorded_exit=nf_band,
        bound=('A final event with an unrecorded exit does not exclude a later SIGXCPU. The worker runs under a 10 s soft '
               'CPU limit, so such a kill would put the worker alone at 10 s or more and the position over budget. '
               'Answers are unaffected: every final event here was replayed by a separate checker.'),
        rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'exits.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k_: v for k_, v in out.items() if k_ != 'rows'}, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
