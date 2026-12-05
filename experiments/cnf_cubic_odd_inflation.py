"""Recognize centered odd inflations from a signed band and deflate the observations."""
from math import gcd, isqrt


def inflate(word, repeat):
    half = repeat//2
    return (0,)*half+tuple(bit for bit in word for _ in range(repeat))+(1,)*half


def boundary_divisor(n, changes, work):
    """Block boundaries before site i require repeat to divide 2*i-1."""
    stride = n
    for i in changes:
        work.charge(3)
        stride = gcd(stride, 2*i-1)
        if stride == 1:
            break
    return stride


def visible_root_size(word, work):
    n = len(word)+1
    if not word or word[0] != 0 or word[-1] != 1:
        return n
    work.charge(n)
    stride = boundary_divisor(n, (i+1 for i in range(1, len(word)) if word[i] != word[i-1]), work)
    return n//stride


def _inner_counts(skew, correlation, repeat, work):
    n = len(skew)
    m, half = n//repeat, repeat//2
    z = skew[::repeat]
    coarse = [m-1]
    crossings = []
    work.charge(8*m)
    for i in range(1, m):
        c, rem = divmod(correlation[i*repeat], repeat)
        t, parity = divmod(m-2-c-2*z[i], 4)
        if rem or parity or t < 0:
            return None
        coarse.append(c)
        crossings.append(t)
    for d in range(1, n):
        h, b = divmod(d, repeat)
        following = (h+1) % m
        cell = h if b <= half else following
        distance = min(d, n-d)
        fringe = (1 if d <= half else -1) if distance <= half else 0
        work.charge(24)
        if skew[d] != z[cell]+fringe:
            return None
        c = (repeat-b)*coarse[h]+b*coarse[following]+2*min(b, repeat-b)*(z[following]-z[h])
        if distance < repeat:
            opposite = max(0, min(-1, half-distance)-max(-half, 1-distance)+1)
            c += 2*max(0, half-distance)-opposite
        if correlation[d] != c:
            return None
    return z, crossings


def inflation_chart(skew, crossings, work):
    n = len(skew)
    if n < 6 or skew[1] != 1:
        return None
    work.charge(n)
    stride = boundary_divisor(n, (i for i in range(2, n) if skew[i] != skew[i-1]), work)
    if stride < 3:
        return None
    divisors = set()
    for d in range(1, isqrt(stride)+1):
        work.charge(3)
        if stride % d == 0:
            divisors.update((d, stride//d))
    work.charge(5*n+len(divisors)*len(divisors).bit_length())
    correlation = [n-1]+[n-2-2*(a+b) for a, b in zip(crossings, reversed(crossings))]
    for repeat in sorted(divisors, reverse=True):
        if not (3 <= repeat < n and repeat % 2):
            continue
        inner = _inner_counts(skew, correlation, repeat, work)
        if inner is not None:
            return repeat, *inner
    return None
