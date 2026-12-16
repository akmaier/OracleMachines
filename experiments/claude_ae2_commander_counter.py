"""AE2: a commander-aligned counter (verifier v12's 'group' counter) and a structural hole proof for commander holes;
whole W5C UNSAT certificates (AC15's family: wphp k = 5, commander holes) at n = 32 / 48 / 64.

Hole: V72.enc_commander over lits (groups of g = k + 2): group registers c_h[j] ("at least j of group h", upward from
every j-subset), running sums R_h[j] ("at least j among groups 0 .. h", upward: prev / c / (prev, c) -> R), unit
(-R_last[k + 1]). Counter: v12's group_at_least(lits, k + 1, top, g) -- the same groups, registers q[h][s] / p[h][s].
Proof (in the hole's and the counter's variables only):
  group lemmas    Q(h, s) = (-q[h][s] v c_h[s]) for every group and s: derived by refuting (group's encoding clauses +
                  group's counter clauses for s) with the units q[h][s], -c_h[s] by V89 CDCL; every learned line is
                  emitted widened by Q(h, s)'s literals (RUP relative to the hole + counter + earlier lines), then
                  Q(h, s) itself. The group gadget has at most 7 literals and 126 + 35 clauses.
  running sums    h = 0: (-p[0][s] v R_0[s]) from Q(0, s) and (-c_0[s] v R_0[s]). h >= 1: AD3's chain for the node
                  (A = groups 0 .. h-1 with registers p[h-1] / R_(h-1), B = group h with q[h] / c_h):
                  L(h, s, i) = (-p[h][s] v R_h[s] v R_(h-1)[i]) for i = 1 .. min(s, |p[h-1]|), then
                  G(h, s) = (-p[h][s] v R_h[s])
  close           the counter's unit p[last][k + 1], G(last, k + 1) and the encoding's unit -R_last[k + 1]: empty clause
Checked: the proof by RUP against local + group_at_least (what v12 checks) for k = 2 .. 5 and m = k n + 1, n = 8, 16,
32; claimed at capacity k - 1 / k + 1 (must fail); and whole W5C certificates (carrier + signed references) for
verifier v12 at n = 32 / 48 / 64 (AC15: the union times out from n = 32), plus the SAT sibling at n = 32 (rejected by
the global count).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae2_commander_counter WORK
Written by Opus (Claude Opus 5.5) for todo.md task AE2.
"""
from collections import Counter
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v12 as V12   # noqa: E402

OUT = Path('experiments/results/ae2-commander-counter')


def commander(vs, k, fresh):
    """V72.enc_commander's construction, returning (clauses, groups, c registers, R registers)."""
    g = k + 2
    groups = [vs[i:i + g] for i in range(0, len(vs), g)]
    out, cs, Rs = [], [], []
    for G in groups:
        c = [fresh() for _ in range(min(k + 1, len(G)))]
        for j in range(1, len(c) + 1):
            for S in combinations(G, j):
                out.append(tuple(-x for x in S) + (c[j - 1],))
        cs.append(c)
    prev = None
    for h, c in enumerate(cs):
        Rh = [fresh() for _ in range(k + 1)]
        for j in range(1, k + 2):
            if prev is not None:
                out.append((-prev[j - 1], Rh[j - 1]))
            for i in range(1, len(c) + 1):
                if i == j:
                    out.append((-c[i - 1], Rh[j - 1]))
                elif i < j and prev is not None:
                    out.append((-prev[j - i - 1], -c[i - 1], Rh[j - 1]))
        Rs.append(Rh)
        prev = Rh
    out.append((-prev[k],))
    return out, groups, cs, Rs


def counter_regs(groups, c, top):
    """v12 group_at_least's register numbering (q per group, p per prefix; p[0] = q[0])."""
    nxt = [top]

    def fresh():
        nxt[0] += 1
        return nxt[0]
    q = [[fresh() for _ in range(min(len(G), c))] for G in groups]
    p = [q[0]]
    total = len(groups[0])
    for h in range(1, len(groups)):
        total += len(groups[h])
        p.append([fresh() for _ in range(min(total, c))])
    return q, p


def proof(lits, k, local, groups, cs, Rs, top):
    import experiments.claude_v89_fast_cdcl as V89
    q, p = counter_regs(groups, k + 1, top)
    lines = []
    for h, G in enumerate(groups):
        for s in range(1, len(q[h]) + 1):
            gad = [cl for cl in local if all(abs(l) in set(G) | set(cs[h]) for l in cl)]
            gad += [[-q[h][s - 1]] + list(T) for T in combinations(G, len(G) - s + 1)]
            C = [-q[h][s - 1], cs[h][s - 1]]
            st, pf = V89.cdcl([list(x) for x in gad] + [[-l] for l in C], Counter())
            assert st == 'UNSAT'
            for ln in pf:
                if ln:
                    lines.append(list(dict.fromkeys(list(ln) + C)))
            lines.append(C)
    for s in range(1, len(p[0]) + 1):
        lines.append([-p[0][s - 1], Rs[0][s - 1]])
    for h in range(1, len(groups)):
        a = p[h - 1]
        for s in range(1, len(p[h]) + 1):
            for i in range(1, min(s, len(a)) + 1):
                lines.append([-p[h][s - 1], Rs[h][s - 1], Rs[h - 1][i - 1]])
            lines.append([-p[h][s - 1], Rs[h][s - 1]])
    lines.append([])
    return lines


def hole(k, n):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    m = k * n + 1
    lits = list(range(1, m + 1))
    local, groups, cs, Rs = commander(lits, k, V62.Fresh(m))
    ref = [tuple(c) for c in V72.enc_commander(lits, k, V62.Fresh(m))]
    assert sorted(map(sorted, local)) == sorted(map(sorted, ref))
    top = max([abs(l) for c in local for l in c] + lits)
    return lits, local, groups, cs, Rs, top


def check(lits, local, k_claim, g, lines):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in lits])
    t0 = time.process_time()
    ok, why = V1.check_rup(V1.normalize([list(c) for c in local] + V12.group_at_least(list(lits), k_claim + 1, top, g)), lines)
    return bool(ok), str(why)[:80], round(time.process_time() - t0, 4)


def main(work):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in (2, 3, 4, 5):
        for n in (8, 16, 32):
            lits, local, groups, cs, Rs, top = hole(k, n)
            t0 = time.process_time()
            lines = proof(lits, k, [list(c) for c in local], groups, cs, Rs, top)
            build = round(time.process_time() - t0, 3)
            ok, why, cpu = check(lits, local, k, k + 2, lines)
            row = dict(k=k, n=n, m=len(lits), local=len(local), lines=len(lines), build_cpu=build, ok=ok, why=why, check_cpu=cpu)
            for kk in (k - 1, k + 1):
                ok2, why2, _ = check(lits, local, kk, k + 2, lines)
                row[f'claimed_at_k={kk}'] = 'accepted' if ok2 else 'rejected'
            rows.append(row)
            print(json.dumps(row), flush=True)
    certs = []
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    k = 5
    for n, sat in ((32, False), (48, False), (64, False), (32, True)):
        cnf = V72.wphp(k, n, sat, 'commander')
        m = k * n + (0 if sat else 1)
        pigeons = [list(c) for c in cnf[:m]]
        fresh = V62.Fresh(m * n)
        holes = []
        for j in range(n):
            hl = [i * n + j + 1 for i in range(m)]
            loc, groups, cs, Rs = commander(hl, k, fresh)
            holes.append((hl, loc, groups, cs, Rs))
        hl, loc, groups, cs, Rs = holes[0]
        top0 = max([abs(l) for c in loc for l in c] + hl)
        t0 = time.process_time()
        pf = proof(hl, k, [list(c) for c in loc], groups, cs, Rs, top0)
        build = round(time.process_time() - t0, 3)
        out = [dict(lits=hl, c=k, local=[list(c) for c in loc], counter='group', group_size=k + 2, proof=pf)]
        for hl2, loc2, *_ in holes[1:]:
            out.append(dict(lits=hl2, c=k, local=[list(c) for c in loc2], counter='group', group_size=k + 2, ref=0, signed=True))
        nv = max(abs(l) for c in cnf for l in c)
        raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
        nm = f'ae2_w5c_{n}_{"sat" if sat else "unsat"}'
        (d / f'{nm}.cnf').write_bytes(raw)
        cp = d / f'{nm}.cert.json'
        cp.write_text(json.dumps(dict(format='oracle-cert-12', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                      pigeons=pigeons, holes=out)))
        t0 = time.process_time()
        ok, why = V12.verify(cp)
        certs.append(dict(n=n, sat=sat, bytes=len(raw), proof_lines=len(pf), build_cpu=build, v12=bool(ok), why=why,
                          verify_cpu=round(time.process_time() - t0, 3)))
        print(json.dumps(certs[-1]), flush=True)
        for f in d.glob(f'{nm}.*'):
            f.unlink()
    (OUT / 'run.json').write_text(json.dumps(dict(holes=rows, certificates=certs), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
