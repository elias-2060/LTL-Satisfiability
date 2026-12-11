"""Equivalence checking, cross-checked against Spot.

1. Known pairs (hand-written, with the expected verdict).
2. Laws of LTL: both sides are equivalent by mathematics, for random f and g.
   compare() must say EQUIVALENT, and Spot must agree.
3. Near misses: pairs that are often but not always equivalent, e.g. F(f & g) and
   F f & F g. Each direction is checked against Spot.
4. Random pairs, each direction checked against Spot.

Every counterexample word is verified by the independent checker.

Usage:  python3 tests/test_compare.py [seed]
"""
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from checker import holds
from compare import compare
from parser import parse
from randomltl import LAWS, NEAR_MISSES, random_formula

ATOMS = ["p", "q", "r"]

KNOWN_PAIRS = [  # (f, g, equivalent?)
    ("F p", "F p & F p", True),
    ("G (p -> F q)", "G (!p | F q)", True),
    ("!(p U q)", "!p R !q", True),
    ("F G p", "!G F !p", True),
    ("p W q", "(p U q) | G p", True),
    ("G F p", "G F p & G F q", False),
    ("G (p -> X q)", "G (p -> F q)", False),
    ("p U q", "F q", False),
    ("X F p", "F X p", True),
    ("G (p & q)", "G p | G q", False),
]


def spot_valid(formula):
    """True iff Spot says the formula is equivalent to true. Errors are not 'no'."""
    run = subprocess.run(["ltlfilt", "-f", formula, "--equivalent-to", "true"],
                         capture_output=True, text=True)
    if run.returncode not in (0, 1):                  # 0 = match, 1 = no match, 2 = error
        raise RuntimeError(f"ltlfilt failed on {formula!r}: {run.stderr.strip()}")
    return run.returncode == 0


def check_pair(f, g):
    """Our verdict in both directions must equal Spot's. Returns True if f and g are equivalent."""
    fg, gf, cex_fg, cex_gf = compare(f, g)
    spot_fg = spot_valid(f"({f}) -> ({g})")
    spot_gf = spot_valid(f"({g}) -> ({f})")
    assert fg == spot_fg, f"'f implies g': ours {fg}, Spot {spot_fg}\n  f = {f}\n  g = {g}"
    assert gf == spot_gf, f"'g implies f': ours {gf}, Spot {spot_gf}\n  f = {f}\n  g = {g}"
    for cex, a, b in ((cex_fg, f, g), (cex_gf, g, f)):
        if cex is not None:                           # a word satisfying a but not b
            u, v = cex
            assert holds(parse(a), u, v) and not holds(parse(b), u, v), \
                f"bad counterexample for {a!r} vs {b!r}"
    return fg and gf


def main(seed=1, instances=8, n_random=60):
    rng = random.Random(seed)

    for f, g, expected in KNOWN_PAIRS:
        assert check_pair(f, g) == expected, f"wrong verdict for {f!r} vs {g!r}"
    print(f"ok  {len(KNOWN_PAIRS)} known pairs")

    for name, lhs, rhs in LAWS:
        for _ in range(instances):
            f, g = random_formula(rng, 2, ATOMS), random_formula(rng, 2, ATOMS)
            a, b = lhs.format(f=f, g=g), rhs.format(f=f, g=g)
            assert check_pair(a, b), f"law '{name}' reported as not equivalent\n  f = {f}\n  g = {g}"
        print(f"ok  law: {name} ({instances} random instances, all equivalent)")

    for name, lhs, rhs in NEAR_MISSES:
        equivalent = 0
        for _ in range(instances):
            f, g = random_formula(rng, 2, ATOMS), random_formula(rng, 2, ATOMS)
            equivalent += check_pair(lhs.format(f=f, g=g), rhs.format(f=f, g=g))
        print(f"ok  near miss: {name} ({equivalent}/{instances} instances equivalent, "
              f"all verdicts agree with Spot)")

    equivalent = 0
    for _ in range(n_random):
        equivalent += check_pair(random_formula(rng, 3, ATOMS), random_formula(rng, 3, ATOMS))
    print(f"ok  {n_random} random pairs ({equivalent} equivalent, all verdicts agree with Spot)")
    print("all good")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)