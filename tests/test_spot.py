"""Our answers against Spot's own decision procedure, on random formulas.

For every random formula f this checks that
  - all four searches (Tarjan ordinary / generalized, nested DFS, BFS) give Spot's
    satisfiable / unsatisfiable answer,
  - every word found satisfies f (independent checker),
  - the negative example is right: !f is unsatisfiable exactly when Spot says f is valid,
    and a negative example really violates f,
  - when f is unsatisfiable, no small lasso word satisfies it (brute force with the
    independent checker, so this part does not depend on Spot at all).

It also checks that our parser reads operator precedence like Spot does.

Usage:  python3 tests/test_spot.py [seed] [number of formulas]
"""
import os
import random
import subprocess
import sys
from itertools import combinations, product

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from checker import holds
from main import solve
from parser import parse
from randomltl import random_formula

ATOMS = ["p", "q", "r"]
# The four (automaton kind, algorithm) combinations that are tested.
CONFIGS = [("ba", "tarjan"), ("gba", "tarjan"), ("ba", "ndfs"), ("ba", "bfs")]

# Texts without brackets, to test that we read the precedence like Spot.
PRECEDENCE = [
    "F p & q", "!p U q", "X p U q", "p U q & r", "p & q U r", "p | q & r", "p & q | r",
    "p -> q | r", "p | q -> r", "G p -> F q", "p -> q -> r", "p U q U r", "p <-> q & r",
    "p & q <-> r", "G F p & G F q", "!G p", "F G p | G F q", "X F p U q", "p R q U r",
    "p W q R r", "p -> q <-> r", "p <-> q -> r", "p U q -> r", "p & !q U r", "!X p & F q",
]


# ---------- asking Spot ----------

def ltlfilt_matches(formula, *options):
    # Run ltlfilt with the given options; exit code 0 means the formula matches.
    run = subprocess.run(["ltlfilt", "-f", formula, *options], capture_output=True, text=True)
    if run.returncode not in (0, 1):                  # 0 = match, 1 = no match, 2 = error
        raise RuntimeError(f"ltlfilt failed on {formula!r}: {run.stderr.strip()}")
    return run.returncode == 0


_has_satisfiable_option = None                        # remembers whether this Spot version has --satisfiable


def spot_satisfiable(formula):
    """Spot's own satisfiability test (--satisfiable in recent versions, otherwise: not equivalent to false)."""
    global _has_satisfiable_option
    if _has_satisfiable_option is None:               # first call: find out once
        probe = subprocess.run(["ltlfilt", "-f", "p", "--satisfiable"], capture_output=True, text=True)
        _has_satisfiable_option = probe.returncode in (0, 1)
        print("using ltlfilt --satisfiable" if _has_satisfiable_option
              else "ltlfilt has no --satisfiable here: using --equivalent-to false instead")
    if _has_satisfiable_option:
        return ltlfilt_matches(formula, "--satisfiable")
    return not ltlfilt_matches(formula, "--equivalent-to", "false")   # satisfiable = not equal to false


def spot_valid(formula):
    return ltlfilt_matches(formula, "--equivalent-to", "true")        # valid = equivalent to true


# ---------- brute force, independent of Spot ----------

def has_small_model(tree, atoms, max_size=3):
    # All letters: every subset of the atoms (with 3 atoms: 8 letters).
    letters = [frozenset(c) for n in range(len(atoms) + 1) for c in combinations(atoms, n)]
    for k in range(1, max_size + 1):
        for word in product(letters, repeat=k):               # every sequence of k letters
            for loop_len in range(1, k + 1):                  # every split into prefix + loop
                if holds(tree, list(word[:k - loop_len]), list(word[k - loop_len:])):
                    return True
    return False


# ---------- the checks ----------

def random_conjunction(rng):
    """Conjunctions are unsatisfiable more often than single random formulas."""
    parts = [random_formula(rng, 3, ATOMS) for _ in range(rng.choice([1, 2, 2, 3]))]
    return " & ".join(f"({p})" for p in parts)


def check_formula(f):
    """Returns (satisfiable, valid)."""
    tree = parse(f)
    expected = spot_satisfiable(f)                    # Spot's answer
    for kind, algo in CONFIGS:
        sat, word = solve(f, kind, algo)              # our answer with this configuration
        assert sat == expected, f"{algo}/{kind}: ours {sat}, Spot {expected}\n  {f}"
        if sat:
            u, v = word
            assert holds(tree, u, v), f"{algo}/{kind}: word does not satisfy\n  {f}"

    # Negative example: f is valid exactly when !f is unsatisfiable.
    valid = spot_valid(f)
    sat_negation, word = solve(f"!({f})", "ba", "tarjan")
    assert (not sat_negation) == valid, f"validity: ours {not sat_negation}, Spot {valid}\n  {f}"
    if sat_negation:
        u, v = word
        assert not holds(tree, u, v), f"negative example satisfies the formula\n  {f}"

    # If the formula is unsatisfiable, no small word may satisfy it (a Spot-free check).
    if not expected:
        assert not has_small_model(tree, ATOMS), f"Spot says unsatisfiable, but a small model exists\n  {f}"
    return expected, valid


def to_spot(t):
    """Our syntax tree back to fully parenthesised text."""
    op = t[0]
    if op == "true":
        return "true"
    if op == "ap":
        return t[1]
    if op == "not":
        return f"!({to_spot(t[1])})"
    if op == "X":
        return f"X ({to_spot(t[1])})"
    # Only "and" and "U" are left (the parser rewrites all other operators into these).
    symbol = {"and": "&", "U": "U"}[op]
    return f"({to_spot(t[1])}) {symbol} ({to_spot(t[2])})"


def check_precedence():
    """Spot's reading of the text and Spot's reading of our parse must be equivalent."""
    bad = []
    for text in PRECEDENCE:
        ours = to_spot(parse(text))                   # how WE read the text, written with brackets
        # If both readings are the same formula, then (text) <-> (ours) is valid in Spot.
        if not spot_valid(f"({text}) <-> ({ours})"):
            bad.append(f"  {text!r}: we read it as {ours}")
    return bad


def main(seed=1, count=150):
    rng = random.Random(seed)
    satisfiable = unsatisfiable = valid = 0           # counters for the summary line
    for _ in range(count):
        sat, is_valid = check_formula(random_conjunction(rng))
        satisfiable += sat
        unsatisfiable += not sat
        valid += is_valid
    print(f"ok  {count} random formulas: {satisfiable} satisfiable, {unsatisfiable} unsatisfiable, "
          f"{valid} valid; 4 searches and negative examples agree with Spot")

    bad = check_precedence()
    if bad:
        print("DIFFERENT precedence from Spot on:")
        print("\n".join(bad))
        sys.exit(1)                                   # a non-zero exit code marks the test as failed
    print(f"ok  operator precedence: {len(PRECEDENCE)} formulas read the same way as Spot")
    print("all good")


if __name__ == "__main__":
    # optional arguments: seed, then number of formulas
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1,
         int(sys.argv[2]) if len(sys.argv) > 2 else 150)