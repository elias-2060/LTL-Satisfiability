"""Trace generation: for many formulas, every generated word must
  - be accepted by the independent checker (positive) / rejected (negative),
  - be distinct from the others (as an infinite word),
  - and the generator must find nothing for unsatisfiable / valid formulas.

Usage:  python3 tests/test_traces.py            (built-in list)
        python3 tests/test_traces.py 'F p' ...  (your own formulas)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from checker import holds
from parser import parse
from traces import canonical, generate

FORMULAS = [
    "F p", "G p", "X p", "p U q", "p W q", "p R q", "G F p & G F q",
    "G (r -> F g)", "G (r -> F g) & F r", "G (a -> X b) & F a",
    "F G p | G F q", "p U (q U r)",
    "G p & F !p",            # unsatisfiable: no positive traces
    "G (p | !p)",            # valid: no negative traces
]


def same_word(a, b):
    """Two infinite words are equal iff they unroll to the same sequence (long enough)."""
    # n is larger than the lengths of both prefixes and loops together, so if the two
    # words differ at all, they differ within the first n letters.
    n = 2 * (len(a[0]) + len(a[1]) + len(b[0]) + len(b[1])) + 2
    def unroll(w):
        u, v = w
        # prefix, then the loop repeated n times (more than we need); keep the first n letters
        return [(list(u) + list(v) * n)[i] for i in range(n)]
    return unroll(a) == unroll(b)


def main(formulas):
    for f in formulas:
        parsed = parse(f)
        for positive in (True, False):                 # positive traces first, then negative
            words = generate(f, count=8, max_len=4, positive=positive)
            for u, v in words:
                # positive words must satisfy f, negative words must violate it
                assert holds(parsed, u, v) == positive, (f, positive, u, v)
                # every word must already be in canonical form
                assert canonical(u, v) == (tuple(u), tuple(v)), "not canonical"
            for i in range(len(words)):                # compare every pair of words
                for j in range(i):
                    assert not same_word(words[i], words[j]), (f, words[i], words[j])
            print(f"ok  {'pos' if positive else 'neg'}  {len(words):2d} traces  {f}")
    # unsatisfiable formula has no positive trace, valid formula has no negative one
    assert generate("G p & F !p", 3, 4, True) == []
    assert generate("G (p | !p)", 3, 4, False) == []
    print("all good")


if __name__ == "__main__":
    main(sys.argv[1:] or FORMULAS)                     # no arguments: use the built-in list