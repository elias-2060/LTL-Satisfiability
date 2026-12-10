"""Equivalence checking on known pairs, plus a cross-check against Spot's ltlfilt."""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from compare import compare

PAIRS = [  # (f, g, equivalent?)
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

for f, g, expected in PAIRS:
    fg, gf, cex_fg, cex_gf = compare(f, g)
    assert (fg and gf) == expected, (f, g)
    spot = subprocess.run(["ltlfilt", "-f", f"({f}) <-> ({g})", "--equivalent-to", "true"],
                          capture_output=True, text=True).stdout.strip() != ""
    assert spot == expected, ("Spot disagrees", f, g)
    print("ok ", "equiv    " if expected else "different", f, " vs ", g)
print("all good")
