"""Real formulas through the whole chain: Spot -> automaton -> our three searches.

For every formula (and its negation) this checks that
  - Tarjan (ordinary and generalized Büchi), nested DFS and BFS all give the same answer,
  - every word found satisfies the formula, according to the independent checker,
  - the BFS word is never longer than the words of Tarjan and nested DFS.

Usage:  python3 tests/test_formulas.py                  (built-in list)
        python3 tests/test_formulas.py 'F p' 'G p'      (your own formulas, as given)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from bfs import shortest_lasso
from checker import holds
from hoa import parse_hoa
from ndfs import find_accepting_state, lasso_from_state
from parser import parse
from tarjan import find_accepting_scc
from translate import translate
from witness import build_lasso, to_word

FORMULAS = [
    "F p", "G p", "X p", "p U q", "p W q", "p R q",
    "G p & F !p",                       # unsatisfiable
    "F G p & F G !p",                   # unsatisfiable
    "X p & X !p",                       # unsatisfiable
    "p U q & G !q",                     # unsatisfiable
    "G F p & G F !p",
    "G F p & G F q",
    "F p & F q & F r",
    "F G p | G F q",
    "G (r -> F g)",
    "G (r -> F g) & F r",
    "G (r -> X F g) & F r",
    "G (a -> X b) & G (b -> X c) & F a",
    "p U (q U r)",
    "G (p -> X q) & F p",
    "F (p & X p & X X p)",
    "X X X p",
    "G (p <-> X !p) & p",
    "(p U q) & (!p U r)",
    "G F p & G F q & G F r & G !(p & q)",
    "true", "false",
]


def check(formula):
    """Returns (satisfiable, {algorithm: word length}) and raises AssertionError on problems."""
    tree = parse(formula)
    ba = parse_hoa(translate(formula, "ba"))
    gba = parse_hoa(translate(formula, "gba"))

    words = {}
    scc, _ = find_accepting_scc(ba)
    words["tarjan"] = to_word(ba, *build_lasso(ba, scc)) if scc is not None else None
    scc, _ = find_accepting_scc(gba)
    words["tarjan-gba"] = to_word(gba, *build_lasso(gba, scc)) if scc is not None else None
    state, _ = find_accepting_state(ba)
    words["ndfs"] = to_word(ba, *lasso_from_state(ba, state)) if state is not None else None
    result, _ = shortest_lasso(ba)
    words["bfs"] = to_word(ba, *result) if result is not None else None

    answers = {name: w is not None for name, w in words.items()}
    assert len(set(answers.values())) == 1, f"algorithms disagree on {formula}: {answers}"

    lengths = {}
    for name, w in words.items():
        if w is None:
            continue
        u, v = w
        assert holds(tree, u, v), f"{name}: word {u} ({v})^w does not satisfy {formula}"
        lengths[name] = len(u) + len(v)
    if lengths:
        assert lengths["bfs"] <= lengths["tarjan"], f"BFS longer than Tarjan on {formula}"
        assert lengths["bfs"] <= lengths["ndfs"], f"BFS longer than nested DFS on {formula}"
    return bool(lengths), lengths


if __name__ == "__main__":
    if len(sys.argv) > 1:
        formulas = sys.argv[1:]
    else:
        formulas = FORMULAS + [f"!({f})" for f in FORMULAS]

    failures = 0
    print(f"{'formula':45} {'answer':14} tarjan ndfs  bfs")
    for f in formulas:
        try:
            sat, lengths = check(f)
        except AssertionError as error:
            failures += 1
            print(f"FAIL  {error}")
            continue
        row = (f"{lengths['tarjan']:6} {lengths['ndfs']:4} {lengths['bfs']:4}" if sat else "")
        print(f"{f:45} {'satisfiable' if sat else 'unsatisfiable':14} {row}")
    print(f"\n{len(formulas) - failures}/{len(formulas)} formulas passed")
    sys.exit(failures > 0)