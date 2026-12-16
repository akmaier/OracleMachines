"""AD3: does a totalizer hole need an extension-variable bridge to a sinz prefix counter, or does a direct RUP proof
exist? (The row claimed the former, at n = 116, k = 3, with < 10 s of checking.)

Observation. Verifier v4 offers counter 'tree' (verify_certificate.tree_at_least): a downward totalizer at-least-(k+1)
over the hole's literals with the SAME balanced split (xs[:len // 2], xs[len // 2:]) as V62.enc_totalizer's upward
totalizer. Node by node the two registers align, so no extension variables are needed. Proof (structural, in the
input's and the verifier-counter's variables only), bottom-up over the tree, for every node N with children A, B and
every count s the counter register c_N[s] ("at least s of N") carries:
  L(N, s, i)  (-c_N[s] v r_N[s] v a_i)      i = 1 .. s, where a_i is A's encoding register (A's input literal at a leaf)
              RUP: the counter clause (-c_N[s] v c_A[i] v c_B[s - i + 1]) with the child lemmas (-c_A[i] v a_i),
              (-c_B[j] v b_j) and the encoding's upward clauses (-a_(i-1) v -b_(s-i+1) v r_N[s]) (and (-b_s v r_N[s]))
  G(N, s)     (-c_N[s] v r_N[s])            RUP from L(N, s, s) and the upward clause (-a_s v r_N[s])
with registers capped as both encodings cap them (encoding: min(|leaves|, k + 1); counter: c registers up to k + 1),
counts beyond a child's capacity dropped. At the root, G(root, k + 1) with the counter's unit c_root[k + 1] and the
encoding's unit (-r_root[k]) closes the proof (the empty clause is RUP).
Checked: the proof's lines by RUP against local + tree_at_least (exactly what v4 checks for counter 'tree'), for k = 2,
3, 4 and m = k n + 1, n = 20, 48, 116 (X253's totalizer miss is k = 3, n = 116); the same proof claimed at capacity
k - 1 and k + 1 (must be rejected); and full mixed-free totalizer wphp certificates (carrier + signed references) for
verifier v4 at n = 20, 48, 116, k = 3, plus the SAT sibling (m = k n) rejected by the global count.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad3_totalizer_tree WORK
Written by Opus (Claude Opus 5.5) for todo.md task AD3.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/ad3-totalizer-tree')


def enc_tree(lits, k, start):
    """V62.enc_totalizer's construction, returning (clauses, tree) with the register lists per node."""
    nxt = [start]
    out = []

    def build(xs):
        if len(xs) == 1:
            return dict(leaf=xs[0], regs=[xs[0]])
        A, B = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        a, b = A['regs'], B['regs']
        r = []
        for _ in range(min(len(a) + len(b), k + 1)):
            nxt[0] += 1
            r.append(nxt[0])
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                if 1 <= i + j <= len(r):
                    out.append(tuple(([-a[i - 1]] if i else []) + ([-b[j - 1]] if j else []) + [r[i + j - 1]]))
        return dict(A=A, B=B, regs=r)
    root = build(list(lits))
    out.append((-root['regs'][k],))
    return out, root


def counter_tree(lits, c, top):
    """verify_certificate.tree_at_least's register numbering per node (its clauses are not needed here)."""
    nxt = [top]

    def build(xs):
        if len(xs) == 1:
            return dict(regs=[xs[0]])
        A, B = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        a, b = A['regs'], B['regs']
        r = []
        for _ in range(min(len(a) + len(b), c)):
            nxt[0] += 1
            r.append(nxt[0])
        return dict(A=A, B=B, regs=r)
    return build(list(lits))


def proof(lits, local_tree, k, top):
    """Lines L / G per node, bottom-up, in the encoding registers r (local_tree) and the verifier counter's c."""
    ref = V1.tree_at_least(list(lits), k + 1, top)
    ctree = counter_tree(lits, k + 1, top)
    lines = []

    def walk(E, C):
        if 'leaf' in E:
            return
        walk(E['A'], C['A'])
        walk(E['B'], C['B'])
        a, b, r = E['A']['regs'], E['B']['regs'], E['regs']
        ca, cb, cr = C['A']['regs'], C['B']['regs'], C['regs']
        for s in range(1, len(cr) + 1):                   # counter register cr[s-1] = "at least s of N"
            if s > len(r):
                continue
            for i in range(1, min(s, len(a)) + 1):
                lines.append([-cr[s - 1], r[s - 1], a[i - 1]])
            lines.append([-cr[s - 1], r[s - 1]])
    walk(local_tree, ctree)
    lines.append([])
    return lines, ref


def check(lits, local, k_claim, lines):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in lits])
    t0 = time.process_time()
    prob = V1.normalize([list(c) for c in local] + V1.tree_at_least(list(lits), k_claim + 1, top))
    ok, why = V1.check_rup(prob, lines)
    return bool(ok), str(why)[:80], round(time.process_time() - t0, 4)


def hole(k, n):
    m = k * n + 1
    lits = list(range(1, m + 1))
    local, tree = enc_tree(lits, k, m)
    top = max([abs(l) for c in local for l in c] + lits)
    return lits, local, tree, top


def main(work):
    import experiments.claude_v62_encoded_capacity as V62
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in (2, 3, 4):
        for n in (20, 48, 116):
            lits, local, tree, top = hole(k, n)
            ref_local = [tuple(c) for c in V62.enc_totalizer(lits, k, V62.Fresh(len(lits)))]
            assert sorted(map(sorted, local)) == sorted(map(sorted, ref_local)), 'enc_tree differs from V62.enc_totalizer'
            t0 = time.process_time()
            lines, _ = proof(lits, tree, k, top)
            build = round(time.process_time() - t0, 4)
            ok, why, cpu = check(lits, local, k, lines)
            row = dict(k=k, n=n, m=len(lits), local=len(local), lines=len(lines), build_cpu=build, ok=ok, why=why, check_cpu=cpu)
            for kk in (k - 1, k + 1):
                ok2, why2, _ = check(lits, local, kk, lines)
                row[f'claimed_at_k={kk}'] = 'accepted' if ok2 else f'rejected ({why2[:40]})'
            rows.append(row)
            print(json.dumps(row), flush=True)
    certs = []
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    for n in (20, 48, 116):
        for sat in (False, True):
            k = 3
            cnf = V62.wphp(k, n, sat, 'totalizer')
            m = k * n + (0 if sat else 1)
            pigeons = [tuple(c) for c in cnf[:m]]
            # holes: hole j's literals are x(i, j) = i n + j + 1; its local clauses are the generator's per-hole block
            fresh = V62.Fresh(m * n)
            holes = []
            for j in range(n):
                hl = [i * n + j + 1 for i in range(m)]
                loc, tr = enc_tree(hl, k, fresh.n)
                fresh.n = max([fresh.n] + [abs(l) for c in loc for l in c])
                holes.append((hl, loc, tr))
            assert sorted(map(sorted, [c for _, loc, _ in holes for c in loc])) == sorted(map(sorted, cnf[m:])), 'hole split mismatch'
            hl, loc, tr = holes[0]
            top0 = max([abs(l) for c in loc for l in c] + hl)
            pf, _ = proof(hl, tr, k, top0)
            out = [dict(lits=hl, c=k, local=[list(c) for c in loc], counter='tree', proof=pf)]
            for hl2, loc2, _ in holes[1:]:
                out.append(dict(lits=hl2, c=k, local=[list(c) for c in loc2], counter='tree', ref=0, signed=True))
            nv = max(abs(l) for c in cnf for l in c)
            raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
            nm = f'ad3_{n}_{"sat" if sat else "unsat"}'
            (d / f'{nm}.cnf').write_bytes(raw)
            p = d / f'{nm}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                         pigeons=[list(x) for x in pigeons], holes=out)))
            t0 = time.process_time()
            ok, why = V4.verify(p)
            certs.append(dict(n=n, sat=sat, bytes=len(raw), proof_lines=len(pf), v4=bool(ok), why=why, verify_cpu=round(time.process_time() - t0, 3)))
            print(json.dumps(certs[-1]), flush=True)
            for q in d.glob(f'{nm}.*'):
                q.unlink()
    (OUT / 'run.json').write_text(json.dumps(dict(holes=rows, certificates=certs), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
