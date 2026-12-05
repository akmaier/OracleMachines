"""Certify the entire complete-profile fiber of a supplied depth-one word at composite sizes."""
from argparse import ArgumentParser
import json
from math import gcd
from pathlib import Path

from .cnf_cubic_cross_components import Work
from .cnf_cubic_pair_mark_decoder import pair_letters, reverse_complement, six_multiple_words
from .cnf_cubic_tile_algebra import trace_polynomial
from .measure_cnf_cubic_pair_mark_decoder import three_traces


def low_frequency_orders(n, switches):
    """Orders in the first 2k+1 nonconstant Fourier samples for k internal switches."""
    return sorted({n//gcd(n, h) for h in range(1, min(n, 2*switches+2))})


def spectral_components(symmetric, work):
    """Return n times each nonzero primitive-order projection, stored at its own period."""
    n = len(symmetric)
    parts = {}
    for period in range(1, n+1):
        work.charge(1)
        if n % period:
            continue
        work.charge(n+3*period)
        folded = [period*sum(symmetric[j::period]) for j in range(period)]
        for d, earlier in parts.items():
            work.charge(1)
            if period % d == 0:
                work.charge(2*period)
                folded = [v-earlier[j % d] for j, v in enumerate(folded)]
        if any(folded):
            parts[period] = folded
    return parts


def seed_fiber(word):
    n = len(word)+1
    v = [0]+[1-2*bit for bit in word]
    skew = [(v[j]-v[-j])//2 for j in range(n)]
    symmetric = [a-b for a, b in zip(v, skew)]
    fold_work = Work(None)
    fold_work.charge(9*n)
    parts = spectral_components(symmetric, fold_work)
    periods = [d for d in range(1, n+1) if n % d == 0]
    free = [int(j > 0 and not skew[j]) for j in range(n)]
    targets = three_traces(word)[:2]
    work = Work(None)
    seed_terms, peak_formal = trace_polynomial(pair_letters(word), work)
    matches = []
    diagonal = numeric = trials = peak = 0
    folds = [{}]
    for period in periods:
        fold_work.charge(n+period+2*len(parts))
        capacity = [sum(free[j::period]) for j in range(period)]
        proper = [d for d in parts if d < period and period % d == 0]
        part = parts.get(period)
        survivors = []
        for signs in folds:
            fold_work.charge(period*(1+3*len(proper)))
            fixed = [sum(signs[d]*parts[d][j % d] for d in proper) for j in range(period)]
            # Fix the first nonzero spectral sign modulo reverse complementation.
            choices = (1, -1) if part is not None and signs else (1,)
            for sign in choices:
                trials += 1
                fold_work.charge(8*period)  # includes the complete capacity scan even on early rejection
                values = fixed if part is None else [a+sign*b for a, b in zip(fixed, part)]
                # At period d the projection is d times each residue-class sum.
                # A sum of k free signs lies in [-k,k] and has the parity of k.
                if any(abs(a) > period*k or (a-period*k) % (2*period) for a, k in zip(values, capacity)):
                    continue
                new = signs if part is None else {**signs, period: sign}
                fold_work.charge(len(new)+1)
                if period < n:
                    survivors.append(new)
                    continue
                diagonal += 1
                fold_work.charge(9*n+12)  # reconstruct, evaluate on X,Y and compare the two scalars
                candidate = tuple(int(skew[j]+values[j]//n < 0) for j in range(1, n))
                if three_traces(candidate)[:2] == targets:
                    numeric += 1
                    terms, coefficient_peak = trace_polynomial(pair_letters(candidate), work)
                    peak_formal = max(peak_formal, coefficient_peak+len(seed_terms))
                    work.charge(len(terms)+len(seed_terms))
                    if terms == seed_terms:
                        fold_work.charge(4*n)
                        canonical = min(candidate, reverse_complement(candidate))
                        matches.append(''.join(map(str, canonical)))
        folds = survivors
        peak = max(peak, len(folds))
    assert len(set(matches)) == len(matches) and ''.join(map(str, min(word, reverse_complement(word)))) in matches
    switches = sum(a != b for a, b in zip(word, word[1:]))
    orders = low_frequency_orders(n, switches)
    orbit_bound = 2**max(0, sum(d in parts for d in orders)-1)
    assert diagonal <= orbit_bound
    return dict(n=n, switches=switches, low_frequency_orders=orders, diagonal_orbit_bound=orbit_bound,
                nonzero_orders=list(parts), fold_trials=trials, peak_sign_vectors=peak,
                diagonal_orbits=diagonal, numeric_orbits=numeric,
                complete_orbits=sorted(matches), projection_and_filter_steps=fold_work.steps,
                projection_slots=sum(map(len, parts.values())), formal_steps=work.steps,
                peak_formal_coefficient_slots=peak_formal)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('multipliers', nargs='+', type=int)
    args = parser.parse_args()
    result = []
    for m in args.multipliers:
        if m < 1:
            parser.error('multipliers must be positive')
        u, v = six_multiple_words(m)
        row = seed_fiber(u)
        assert ''.join(map(str, min(v, reverse_complement(v)))) in row['complete_orbits']
        result.append(row)
        print(m, row['fold_trials'], row['diagonal_orbits'], len(row['complete_orbits']), flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
