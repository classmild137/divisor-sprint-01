import os
from math import gcd, isqrt, prod

# Primes below 1000, grouped so each group's product fits in 62 bits.
# One gcd against a group product tests every prime in the group at once:
# gcd(n, product) > 1 only when some prime in the group divides n, so a
# single gcd skips whole groups for hard primes and semiprimes.
_GROUPS = []
_primes = []
_sieve = bytearray(b"\x01") * 1000
for _i in range(2, 1000):
    if _sieve[_i]:
        _primes.append(_i)
        _sieve[_i * _i :: _i] = b"\x00" * len(_sieve[_i * _i :: _i])
_prod = 1
_group = []
for _p in _primes:
    if _prod * _p >= 1 << 62:
        _GROUPS.append((_prod, _group))
        _prod = 1
        _group = []
    _prod *= _p
    _group.append(_p)
if _group:
    _GROUPS.append((_prod, _group))
_PRIMORIAL = prod(_primes)
del _sieve, _i, _p, _prod, _group

# Deterministic Miller-Rabin bases for every n < 2^64 (known 7-base set,
# exact on this range, so no probabilistic error reaches Pollard-Brent).
_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def _is_prime(n):
    # Caller has extracted every prime factor below 1000, so n is odd,
    # above 1000, and coprime to every small prime.
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    for a in _BASES:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _rho(n):
    # Pollard's rho, Brent cycle search, batched gcd.
    # Start and constant derive deterministically from n, so the run is
    # reproducible and avoids the planted x^2+1-from-2 failures.
    seed = (n ^ (n >> 33)) * 2654435761
    c = (seed >> 17) % (n - 3) + 1
    y = seed % n
    while True:
        r = 1
        q = 1
        g = 1
        ys = y
        x = y
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                lim = r - k
                if lim > 256:
                    lim = 256
                for _ in range(lim):
                    y = (y * y + c) % n
                    d = x - y
                    if d:
                        q = q * d % n
                g = gcd(q, n)
                k += 256
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if g != n:
            return g
        c += 1
        if c >= n - 2:
            c = 1
        y = (y + 1) % n


def _factor(m, mult, fac):
    if m == 1:
        return
    if gcd(m, _PRIMORIAL) != 1:
        for group_prod, group in _GROUPS:
            if m == 1:
                break
            if gcd(m, group_prod) == 1:
                continue
            for prime in group:
                if m % prime == 0:
                    e = 0
                    while m % prime == 0:
                        m //= prime
                        e += 1
                    fac[prime] = fac.get(prime, 0) + e * mult
                    if m == 1:
                        break
    if m == 1:
        return
    r = isqrt(m)
    if r * r == m:
        _factor(r, mult * 2, fac)
        return
    if _is_prime(m):
        fac[m] = fac.get(m, 0) + mult
        return
    d = _rho(m)
    _factor(d, mult, fac)
    _factor(m // d, mult, fac)


def _sigma(n):
    fac = {}
    _factor(n, 1, fac)
    result = 1
    for prime, e in fac.items():
        term = 1
        power = 1
        for _ in range(e):
            power *= prime
            term += power
        result *= term
    return result


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read().split()
    count = int(data[0])
    cache = {}
    out = []
    for token in data[1 : 1 + count]:
        x = int(token)
        ans = cache.get(x)
        if ans is None:
            ans = _sigma(x)
            cache[x] = ans
        out.append(str(ans))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
        f.write("\n".join(out))
        f.write("\n")


if __name__ == "__main__":
    main()
