"""AC3: does AB3's probing time survive completing the bijection? Every stage timed under one 10 s clock per attempt.

AB3's recorded 'cpu' for the probing recoverer stops after X184.recover_fast; full_map_probing (completing the carry map),
the multiset reconstruction, X150's proof / model construction and the replay on the original source come after it.
Here, for both of AB3's recoverers (syntactic: X154.recover; probing: X184.recover_fast + full_map_probing), each
attempt runs its stages in order inside one 10 s CPU slice (V93) and records each stage's CPU:
  recognition   the recoverer
  completion    full_map_probing (probing only; syntactic returns a complete map)
  bijection     the map covers every input variable once (AB3's test)
  multiset      the template AA5.adder_build(s, t, R) mapped through the map equals the input as a clause multiset
  construction  X150.decide(s, t, R) and mapping its model / lemma lines to the input's literals
  replay        the model checked on every input clause, or the lines checked by check_rup on the normalised input
An attempt that runs out of the clock records the stage it was in (a loss charged to that stage).
Inputs: AB3's rows, regenerated exactly as AB3 builds them (positives, reversals, coupled and interface controls; the
counts are checked against AB3's run.json), and AB4's width-three controls: s = 3, t = 4 / 16 / 64, UNSAT / SAT, table (Y11) and adder (AA5),
canonical and random labels (24 sources, built as AB4 builds them).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac3_probe_completion
Written by Opus (Claude Opus 5.5) for todo.md task AC3.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/ac3-probe-completion')
CLOCK = 10.0


def sources():
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_y11_recursive_rule as Y11
    for s in (2, 4, 6, 8, 10, 12):
        for t in (4, 16, 64):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf = AA5.adder_build(s, t, R)[0]
                yield 'ab3', 'positive', f'{s}_{t}_{tag}', AB3.signed_perm(cnf, f'ab3:{s}:{t}:{tag}'), True
                if t == 16:
                    for rk in ('bits', 'layers', 'complement'):
                        yield 'ab3', f'reversal_{rk}', f'{s}_{t}_{tag}', AB3.signed_perm(AB3.reversal(rk, s, t, R), f'ab3:rev:{rk}:{s}:{t}:{tag}'), True
                    yield 'ab3', 'coupled', f'{s}_{t}_{tag}', AB3.signed_perm(AB3.coupled(s, t, R), f'ab3:cpl:{s}:{t}:{tag}'), False
                    yield 'ab3', 'interface', f'{s}_{t}_{tag}', AB3.signed_perm(AB3.interface(s, t, R), f'ab3:ifc:{s}:{t}:{tag}'), False
    s = 3
    for t in (4, 16, 64):
        St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
        rng = random.Random(f'x150:{s}:{t}')
        extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
        Ru = sorted(set(St) | set(extra))
        Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
        for tag, R in (('unsat', Ru), ('sat', Rs)):
            for enc in ('table', 'adder'):
                cnf = (Y11.build(s, t, R) if enc == 'table' else AA5.adder_build(s, t, R))[0]
                yield 'ab4', f'{enc}_canonical', f'{s}_{t}_{tag}', [tuple(c) for c in cnf], enc == 'adder'
                yield 'ab4', f'{enc}_random', f'{s}_{t}_{tag}', AB3.signed_perm(cnf, f'ab4:{enc}:{s}:{t}:{tag}'), enc == 'adder'


def attempt(name, cnf):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x150_adder_route as X150
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x184_fast_recovery as X184
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    st = {}
    stage = ['recognition']
    t_all = time.process_time()

    def timed(label, f):
        stage[0] = label
        t0 = time.process_time()
        v = f()
        st[label] = round(time.process_time() - t0, 4)
        return v

    def run():
        rec = timed('recognition', lambda: (X154.recover if name == 'syntactic' else X184.recover_fast)(cnf))
        if rec is None:
            return 'declined'
        if name == 'probing':
            rec = timed('completion', lambda: AB3.full_map_probing(cnf, rec))
            if rec is None:
                return 'completion_failed'
        s, t, R, tv = rec
        if not timed('bijection', lambda: AB3.bijection(tv, cnf)):
            return 'not_bijection'
        tmpl = AA5.adder_build(s, t, R)[0]
        key = X150.key
        if not timed('multiset', lambda: Counter(map(key, [tuple(tv[abs(l)] * (1 if l > 0 else -1) for l in c) for c in tmpl])) == Counter(map(key, cnf))):
            return 'multiset_mismatch'

        def construct():
            verdict, cert, _ = X150.decide(s, t, R)
            if verdict == 'SAT':
                return verdict, {abs(tv[v]): (val if tv[v] > 0 else not val) for v, val in cert.items() if v in tv}
            return verdict, [[tv[abs(l)] * (1 if l > 0 else -1) for l in ln] for ln in cert]
        verdict, ev = timed('construction', construct)

        def replay():
            if verdict == 'SAT':
                return all(any(ev.get(abs(l), False) == (l > 0) for l in cl) for cl in cnf)
            ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), ev)
            return bool(ok)
        ok = timed('replay', replay)
        return f'decided_{verdict}' if ok else 'replay_failed'
    try:
        res = V93.run_slice(run, CLOCK)
    except (V93.Slice, TimeoutError):
        res = f'clock_in_{stage[0]}'
    except Exception as e:
        res = f'error {type(e).__name__}'
    return dict(result=res, stages=st, total=round(time.process_time() - t_all, 4))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for src, kind, label, cnf, member in sources():
        raw = ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf).encode()
        row = dict(src=src, kind=kind, label=label, member=member, clauses=len(cnf), sha256=hashlib.sha256(raw).hexdigest())
        for name in ('syntactic', 'probing'):
            row[name] = attempt(name, cnf)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    dec = lambda x: x['result'].startswith('decided')
    s = {}
    for grp in sorted({(r['src'], r['kind']) for r in rows}):
        rs = [r for r in rows if (r['src'], r['kind']) == grp]
        s[f'{grp[0]}:{grp[1]}'] = {name: dict(n=len(rs), outcomes=dict(Counter(r[name]['result'] for r in rs)),
                                              max_total=max(r[name]['total'] for r in rs),
                                              max_stage={k: max(r[name]['stages'].get(k, 0) for r in rs) for k in ('recognition', 'completion', 'bijection', 'multiset', 'construction', 'replay')})
                                   for name in ('syntactic', 'probing')}
    s['losses'] = [(r['src'], r['kind'], r['label'], name, r[name]['result']) for r in rows for name in ('syntactic', 'probing')
                   if r['member'] and r[name]['result'].startswith('clock_in')]
    s['false_accepts'] = [(r['src'], r['kind'], r['label'], name) for r in rows if not r['member'] for name in ('syntactic', 'probing') if dec(r[name])]
    s['probing_completion_share'] = sorted(round(r['probing']['stages'].get('completion', 0) / max(r['probing']['total'], 1e-9), 3) for r in rows if dec(r['probing']))[-5:]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k in ('losses', 'false_accepts', 'probing_completion_share')}, indent=1))


if __name__ == '__main__':
    main()
