"""U31-08: how do collective tests change with three possible scores? (Abstract level.)

On the actual transfer relations of U31-01 (T31-03 structures with at most 7 types; t -> S by the matching
criterion), with C(S) = {t : t -> S}:
  * valid ternary scores f: types -> {1, 2, 3} with t -> S implying f(t) >= min f(S) for nonempty S, enumerated
    directly; check that f is valid exactly when E_3 = f^-1(3) and E_2 = f^-1({2, 3}) are C-closed (a chain);
  * the attained set of S under f: 1 iff S is not within E_2, 3 iff S meets E_3, and the interior value 2 iff S meets
    E_2 \\ E_3;
  * characterization: S ~ S' under every valid ternary score iff C(S) = C(S') and, for every C-closed E (the empty
    set included),  R_E(S) = R_E(S'),  where  R_E(X) = {t : C(E u {t}) meets X \\ E};  R_empty is D. Checked against
    the brute-force ternary responses for every pair of families;
  * counts: pairs equivalent for binary scores (equal C and D) but separated by the interior value, and the closed
    sets E that separate them first.

Writes experiments/results/u31-08-three/three.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_t31_03_collective import Structure, structures

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-08-three'
MAXT = 7


def audit(st):
    n = len(st.types)
    full = 1 << n
    mem = [[t for t in range(n) if m >> t & 1] for m in range(full)]
    tr = [[m != 0 and st.transfers(t, set(mem[m])) for m in range(full)] for t in range(n)]
    C = [sum(1 << t for t in range(n) if tr[t][m]) for m in range(full)]
    closed = [E for E in range(full) if C[E] == E or E == 0]
    fs = []
    chain_ok = True
    for f in itertools.product((1, 2, 3), repeat=n):
        v = all(not tr[t][m] or f[t] >= min(f[s] for s in mem[m]) for t in range(n) for m in range(1, full))
        E3 = sum(1 << t for t in range(n) if f[t] == 3)
        E2 = sum(1 << t for t in range(n) if f[t] >= 2)
        chain_ok &= v == ((E3 in closed) and (E2 in closed))
        if v:
            fs.append(f)
    resp = [tuple(frozenset(f[t] for t in mem[m]) for f in fs) for m in range(full)]

    def R(E, X):
        Y = X & ~E
        return sum(1 << t for t in range(n) if C[E | (1 << t)] & Y)
    sig = [(C[m],) + tuple(R(E, m) for E in closed) for m in range(full)]
    D = [R(0, m) for m in range(full)]
    char_ok = all((resp[a] == resp[b]) == (sig[a] == sig[b]) for a in range(1, full) for b in range(a + 1, full))
    binary_eq_ternary_diff = sum(1 for a in range(1, full) for b in range(a + 1, full)
                                 if C[a] == C[b] and D[a] == D[b] and resp[a] != resp[b])
    sizes = []
    for a in range(1, full):
        for b in range(a + 1, full):
            if C[a] == C[b] and D[a] == D[b] and resp[a] != resp[b]:
                sizes.append(min(bin(E).count('1') for E in closed if R(E, a) != R(E, b)))
    return dict(types=n, valid_ternary=len(fs), closed_sets=len(closed), chain_iff_valid=chain_ok,
                characterization=char_ok, binary_equivalent_ternary_separated=binary_eq_ternary_diff,
                smallest_separating_E=min(sizes) if sizes else None, D_is_R_empty=all(
                    D[m] == sum(1 << t for t in range(n) if any(st.single[s][t] or s == t for s in mem[m]))
                    for m in range(full)))


def main():
    data, ok = {}, True
    for label, mixed in (('positive_private_structures', False), ('mixed_sign_two_nonunit_structures', True)):
        tot = dict(cases=0, skipped_over_7_types=0, failures=dict(chain=0, characterization=0, D=0),
                   binary_equivalent_ternary_separated=0, smallest_separating_E={})
        for core in structures(mixed):
            for beta in (1, -1):
                st = Structure(core, beta)
                if len(st.types) > MAXT:
                    tot['skipped_over_7_types'] += 1
                    continue
                r = audit(st)
                tot['cases'] += 1
                tot['failures']['chain'] += not r['chain_iff_valid']
                tot['failures']['characterization'] += not r['characterization']
                tot['failures']['D'] += not r['D_is_R_empty']
                tot['binary_equivalent_ternary_separated'] += r['binary_equivalent_ternary_separated']
                if r['smallest_separating_E'] is not None:
                    k = str(r['smallest_separating_E'])
                    tot['smallest_separating_E'][k] = tot['smallest_separating_E'].get(k, 0) + 1
        data[label] = tot
        ok &= not any(tot['failures'].values())
        print(label, tot, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'three.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
