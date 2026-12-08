"""V18: a watched-literal RUP checker, and V15's orientation proofs under V2's cold 10 s deadline.

Engine: two-watched-literal unit propagation with a trail; level-0 units are
permanent; rup(C) assigns not C, propagates, reports a conflict and undoes
the trail; add(C) adds a lemma with watches. check(clauses, proof) accepts
iff every line is RUP over the clauses plus the earlier lines and the last
line is empty. Written independently of F45 (which scans every clause per
propagation step).

Phases:
  1. agreement: on every V15 proof (33) and on forgeries (the empty clause
     alone; an unjustified unit then the empty clause; a proof truncated
     before its root) and 5 random one-literal deletions in each of the first
     3 proofs, fast check == F45.check;
  2. deadline: V2's harness (fresh process, RLIMIT_CPU = 10 s from process
     start): import, load, F114 route, orientation lists, proof build (leaf
     tests with the fast engine), write, fast check. No router code is
     trusted by the check.

Run from the repository root: python3 -m experiments.claude_v18_fast_rup
Written by Opus (Claude Opus 5.5) for todo.md task V18.
"""
import time
T0 = time.process_time()
import gzip
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path

import experiments.claude_v2_charged_proofs as V2

OUT = Path('experiments/results/claude-v18-fast-rup')
V15_PROOFS = Path('experiments/results/claude-v15-pr-export/proofs')


class Engine:
    def __init__(self, clauses):
        self.cls, self.watch, self.val, self.trail = [], {}, {}, []
        self.conflict = False
        for c in clauses:
            self.add(c)

    def value(self, l):
        v = self.val.get(abs(l))
        return None if v is None else (v if l > 0 else not v)

    def assign(self, l):
        self.val[abs(l)] = l > 0
        self.trail.append(l)

    def propagate(self, start):
        """Propagate trail[start:]; True on conflict."""
        i = start
        while i < len(self.trail):
            false_lit = -self.trail[i]
            i += 1
            ws = self.watch.get(false_lit, [])
            j = 0
            while j < len(ws):
                ci = ws[j]
                c = self.cls[ci]
                if c[0] == false_lit:
                    c[0], c[1] = c[1], c[0]
                if self.value(c[0]) is True:
                    j += 1
                    continue
                for k in range(2, len(c)):
                    if self.value(c[k]) is not False:
                        c[1], c[k] = c[k], c[1]
                        self.watch.setdefault(c[1], []).append(ci)
                        ws[j] = ws[-1]
                        ws.pop()
                        break
                else:
                    v0 = self.value(c[0])
                    if v0 is False:
                        return True
                    if v0 is None:
                        self.assign(c[0])
                    j += 1
        return False

    def add(self, c):
        c = list(dict.fromkeys(c))
        if self.conflict:
            return
        if not c:
            self.conflict = True
            return
        c.sort(key=lambda l: {None: 0, True: 0, False: 1}[self.value(l)])
        if len(c) == 1 or self.value(c[1]) is False:
            if self.value(c[0]) is False:
                self.conflict = True
                return
            if self.value(c[0]) is None:
                start = len(self.trail)
                self.assign(c[0])
                if self.propagate(start):
                    self.conflict = True
                    return
        if len(c) >= 2:
            ci = len(self.cls)
            self.cls.append(c)
            self.watch.setdefault(c[0], []).append(ci)
            self.watch.setdefault(c[1], []).append(ci)

    def rup(self, c):
        if self.conflict:
            return True
        start = len(self.trail)
        result = False
        for l in c:
            v = self.value(l)
            if v is True:
                result = True
                break
            if v is None:
                self.assign(-l)
        if not result:
            result = self.propagate(start)
        for l in self.trail[start:]:
            del self.val[abs(l)]
        del self.trail[start:]
        return result

    def assumptions_conflict(self, lits):
        """UP conflict under the given literals (used to test leaves)."""
        return self.rup([-l for l in lits])


def check(clauses, proof):
    e = Engine(clauses)
    for c in proof:
        if not e.rup(c):
            return False, f'clause {list(c)} is not RUP'
        e.add(c)
    return (True, 'accepted') if proof and len(proof[-1]) == 0 else (False, 'no empty clause')


def read_proof(path):
    with gzip.open(path, 'rt') as fh:
        return [tuple(int(v) for v in line.split()[:-1]) for line in fh if line.strip()]


def build_fast(cnf, plus, minus, covs):
    """V15's orientation proof, leaf tests by the fast engine (same lines as V15 when no cover split)."""
    import experiments.claude_v15_pr_export as V15
    e = Engine([tuple(c) for c in cnf])
    saved = V15.up
    V15.up = lambda clauses, assign: None if e.assumptions_conflict(
        [v if b else -v for v, b in assign.items()]) else {}
    try:
        return V15.orientation_proof(cnf, plus, minus, covs)
    finally:
        V15.up = saved


def attempt(name):
    V2.STATE.update(stage='import', cpu={}, mark=T0)
    resource.setrlimit(resource.RLIMIT_CPU, (V2.LIMIT, V2.LIMIT + 2))
    signal.signal(signal.SIGXCPU, V2.on_xcpu)
    from collections import Counter
    import experiments.claude_f114_union as F114
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f67_pruned_certificates as F67
    import experiments.claude_v15_pr_export as V15
    V2.stage('load')
    raw, cnf = V2.load(name)
    V2.stage('route')
    answer, _ = F114.route(raw, Counter())
    if answer is not False:
        V2.finish(dict(outcome='declined' if answer is None else 'wrong_sat'))
    V2.stage('lists')
    plus, minus = V15.orientation_lists(cnf)
    with F42.both_sides():
        covs = F67.structure(cnf)[2]
    V2.stage('build')
    proof, bad = build_fast(cnf, plus, minus, covs)
    if proof is None:
        V2.finish(dict(outcome='no_proof'))
    V2.stage('write')
    path = OUT / 'proofs' / f'{name}.rup'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in proof))
    V2.stage('check')
    lines = [tuple(int(v) for v in l.split()[:-1]) for l in path.read_text().splitlines()]
    ok, why = check([tuple(c) for c in cnf], lines)
    path.unlink()
    V2.finish(dict(outcome='certified' if ok else f'rejected:{why}', lines=len(lines)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f45_rup_proofs as F45
    if not V2.SOURCES.exists():
        V2.prepare()
    order = json.loads((V2.OUT / 'run.json').read_text())['order']
    agree = []
    for name in order:
        raw, cnf = V2.load(name)
        src = [tuple(c) for c in cnf]
        proof = read_proof(V15_PROOFS / f'{name}.rup.gz')
        t0 = time.process_time()
        fast = check(src, proof)
        t1 = time.process_time()
        row = dict(name=name, lines=len(proof), fast=fast[0], fast_cpu=round(t1 - t0, 3))
        if name == order[0]:
            forg = {'empty_alone': [()], 'unjustified_unit': [(proof[-2][0] if proof[-2] else 1,), ()],
                    'truncated': proof[:-1]}
            row['forgeries'] = {k: dict(fast=check(src, p)[0], f45=F45.check(src, p)[0]) for k, p in forg.items()}
            t2 = time.process_time()
            row['f45'] = F45.check(src, proof)[0]
            row['f45_cpu'] = round(time.process_time() - t2, 3)
        if name in order[:3]:
            import random
            rng = random.Random(18)
            muts = []
            for _ in range(5):
                i = rng.randrange(len(proof) - 1)
                if len(proof[i]) < 2:
                    continue
                c = list(proof[i])
                del c[rng.randrange(len(c))]
                mp = proof[:i] + [tuple(c)] + proof[i + 1:]
                muts.append(dict(line=i, fast=check(src, mp)[0], f45=F45.check(src, mp)[0]))
            row['mutations'] = muts
            row['mutations_agree'] = all(m['fast'] == m['f45'] for m in muts)
        agree.append(row)
        print(json.dumps(row), flush=True)
    rows = []
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for name in order:
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_v18_fast_rup', '--attempt', name],
                               capture_output=True, text=True, timeout=120)
            lines = [l for l in p.stdout.splitlines() if l.startswith('{')]
            r = json.loads(lines[-1]) if lines else dict(outcome=f'crashed:rc={p.returncode}', stderr=p.stderr[-400:])
            r['name'] = name
            rows.append(r)
            log.write(json.dumps(r) + '\n')
            log.flush()
            print(json.dumps(r), flush=True)
    from collections import Counter
    summary = dict(agreement=dict(proofs=len(agree), fast_accepts=sum(r['fast'] for r in agree),
                                  fast_cpu_median=sorted(r['fast_cpu'] for r in agree)[len(agree) // 2],
                                  fast_cpu_max=max(r['fast_cpu'] for r in agree),
                                  forgeries=agree[0].get('forgeries'), f45_cpu_first=agree[0].get('f45_cpu'),
                                  mutations=sum(len(r.get('mutations', [])) for r in agree),
                                  mutations_agree=all(r.get('mutations_agree', True) for r in agree)),
                   deadline=dict(outcomes=dict(Counter(r['outcome'] for r in rows)),
                                 certified=sorted(r['name'] for r in rows if r['outcome'] == 'certified')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, agreement=agree, attempts=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        attempt(sys.argv[sys.argv.index('--attempt') + 1])
    else:
        main()
