"""Are two LTL formulas equivalent?   (utility 1 of the project: comparison)

PLACE IN THE PIPELINE
    Built on top of main.solve(): it needs nothing but a satisfiability check.

f and g are equivalent iff  f <-> g  is valid, i.e. iff  !(f <-> g)  is
unsatisfiable. We split this into the two directions:

    f implies g   iff   f & !g  is unsatisfiable
    g implies f   iff   g & !f  is unsatisfiable

A satisfying word of  f & !g  is a counterexample: it satisfies f but not g.
Both words are verified by the independent checker.

WHAT TO SAY IN THE PRESENTATION
    "Comparison is reduced to satisfiability: f implies g exactly when no word satisfies f
    but violates g. If a word does exist, it is a counterexample that explains WHY the
    formulas differ, and our checker confirms it."
"""
import sys

from checker import holds
from parser import parse
from main import solve
from witness import show


def implies(f, g, kind="ba", algo="tarjan"):
    """Returns (True, None) if every word of f satisfies g, else (False, (u, v)) with
    a word that satisfies f but not g."""
    sat, word = solve(f"({f}) & !({g})", kind, algo)   # brackets keep the precedence right
    if not sat:
        return True, None                              # no counterexample: f implies g
    u, v = word
    # Safety check with the independent checker: the word must satisfy f and violate g.
    assert holds(parse(f), u, v) and not holds(parse(g), u, v), "checker disagrees"
    return False, word


def compare(f, g, kind="ba", algo="tarjan"):
    """Returns (f_implies_g, g_implies_f, counter_fg, counter_gf)."""
    fg, cex_fg = implies(f, g, kind, algo)             # direction 1
    gf, cex_gf = implies(g, f, kind, algo)             # direction 2
    return fg, gf, cex_fg, cex_gf


def report(f, g, kind="ba", algo="tarjan"):
    fg, gf, cex_fg, cex_gf = compare(f, g, kind, algo)
    if fg and gf:
        print("EQUIVALENT")                            # implication in both directions
        return True
    if fg:
        print("NOT EQUIVALENT: the first formula implies the second, but not conversely")
    elif gf:
        print("NOT EQUIVALENT: the second formula implies the first, but not conversely")
    else:
        print("NOT EQUIVALENT: neither formula implies the other")
    # Print each counterexample word that exists.
    for cex, sat_name, not_name in ((cex_fg, "first", "second"), (cex_gf, "second", "first")):
        if cex:
            u, v = cex
            print(f"  word satisfying the {sat_name} but not the {not_name}:",
                  (show(u) + " " if u else "") + "(", show(v), ")^w")
    return False


# python3 compare.py 'F p' 'true U p'   -> exit code 0 if equivalent, 1 if not
if __name__ == "__main__":
    ap_args = sys.argv[1:]
    if len(ap_args) != 2:
        sys.exit("usage: python3 compare.py 'formula1' 'formula2'")
    sys.exit(0 if report(*ap_args) else 1)