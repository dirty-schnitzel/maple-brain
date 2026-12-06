"""PLAN-arduino-kick step 1: how many hunts per arm the gate needs.

Each hunt runs to a fixed cap; its outcome is "kicked before the cap" or not. Two arms of n hunts each
(Arduino, SendInput). The gate is Fisher's exact test, one-sided (Arduino kicked more often), p < 0.05.

Prints, for n = 4..10 a side:
  - the weakest results that still pass (kicked a of n on Arduino against b of n on SendInput),
  - the chance to pass (the power) for a few true kick rates (pA on Arduino, pS on SendInput).

    .venv\\Scripts\\python tools\\hw\\kick_power.py
"""
from math import comb


def fisher_one_sided(a: int, b: int, n: int) -> float:
    """P(the Arduino arm has >= a kicks | a + b kicks in 2n hunts) under no difference."""
    k = a + b
    total = comb(2 * n, k)
    return sum(comb(n, i) * comb(n, k - i) for i in range(a, min(n, k) + 1)) / total


def binom(n: int, k: int, p: float) -> float:
    return comb(n, k) * p ** k * (1 - p) ** (n - k)


def power(n: int, pa: float, ps: float, alpha: float = 0.05) -> float:
    return sum(binom(n, a, pa) * binom(n, b, ps)
               for a in range(n + 1) for b in range(n + 1)
               if fisher_one_sided(a, b, n) < alpha)


def main() -> None:
    rates = [(0.9, 0.1), (0.9, 0.3), (0.8, 0.2), (0.7, 0.2), (0.6, 0.2), (0.5, 0.1)]
    print("n a side | weakest passing results (Arduino kicked / SendInput kicked : p)")
    for n in range(4, 11):
        edge = []
        for b in range(n):
            for a in range(b + 1, n + 1):
                p = fisher_one_sided(a, b, n)
                if p < 0.05:
                    edge.append(f"{a}/{b}: {p:.3f}")
                    break
        print(f"  {n:2d}     | " + "   ".join(edge))
    print()
    print("power (chance the gate passes) for true kick rates pA / pS before the cap")
    print("n a side | " + " | ".join(f"{pa:.1f}/{ps:.1f}" for pa, ps in rates))
    for n in range(4, 11):
        print(f"  {n:2d}     | " + " | ".join(f"{power(n, pa, ps):7.2f}" for pa, ps in rates))


if __name__ == "__main__":
    main()
