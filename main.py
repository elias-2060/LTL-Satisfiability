"""main.py -- the command-line program that ties everything together.

PIPELINE (this file is the conductor)
    formula -> translate.py -> hoa.py -> [tarjan | ndfs | bfs] -> witness.py -> word -> checker.py

Examples:
    python3 main.py 'F p'                       satisfiable? give an example word
    python3 main.py 'G p & F !p' --algo bfs     choose the search algorithm
    python3 main.py 'G (p -> F q)' --negative   give a word that VIOLATES the formula
    python3 main.py 'F p' --traces 3            list 3 different satisfying words

WHAT TO SAY IN THE PRESENTATION
    "solve() is the whole algorithm in one function: translate, parse, search, build a word.
    The negative example is the same procedure applied to the negated formula !f: a word
    that satisfies !f violates f. If !f is unsatisfiable, then f is valid (always true).
    After every answer we verify the word with the independent checker."
"""
import argparse   # reading command-line options

from bfs import shortest_lasso
from checker import holds
from hoa import parse_hoa
from ndfs import find_accepting_state, lasso_from_state
from parser import parse
from tarjan import find_accepting_scc
from traces import generate, show_word
from translate import translate
from witness import build_lasso, show, to_word


def solve(formula, kind="ba", algo="tarjan"):
    """Returns (satisfiable, (u, v) or None)."""
    aut = parse_hoa(translate(formula, kind))        # formula -> Spot -> Automaton object
    if algo == "tarjan":
        scc, _ = find_accepting_scc(aut)             # search 1
        if scc is None:
            return False, None                       # no accepting SCC: unsatisfiable
        prefix, loop = build_lasso(aut, scc)         # turn the SCC into a path
    elif algo == "ndfs":
        state, _ = find_accepting_state(aut)         # search 2
        if state is None:
            return False, None
        prefix, loop = lasso_from_state(aut, state)
    else:
        result, _ = shortest_lasso(aut)              # search 3 (bfs)
        if result is None:
            return False, None
        prefix, loop = result
    return True, to_word(aut, prefix, loop)          # edges -> letters


def main():
    # ---- define the command-line options ----
    ap = argparse.ArgumentParser(description="LTL satisfiability checker")
    ap.add_argument("formula")                                   # positional: the formula
    ap.add_argument("--kind", choices=["ba", "gba"], default="ba", help="automaton type")
    ap.add_argument("--algo", choices=["tarjan", "ndfs", "bfs"], default="tarjan",
                    help="search algorithm")
    ap.add_argument("--negative", action="store_true",           # a flag without a value
                    help="look for a word that violates the formula (checks !formula)")
    ap.add_argument("--traces", type=int, metavar="N",
                    help="list N distinct traces (satisfying, or violating with --negative)")
    ap.add_argument("--max-len", type=int, default=6,
                    help="with --traces: maximum run lasso length (default 6)")
    args = ap.parse_args()
    # ndfs and bfs only understand ONE accepting set, so they cannot be combined with gba.
    if args.algo in ("ndfs", "bfs") and args.kind == "gba":
        ap.error("ndfs and bfs only work with --kind ba")

    # ---- mode 1: list several traces ----
    if args.traces:
        if args.kind == "gba":
            ap.error("--traces only works with --kind ba")
        words = generate(args.formula, args.traces, args.max_len, not args.negative)
        name = "violating" if args.negative else "satisfying"
        print(f"{len(words)} {name} trace(s):")
        for w in words:
            print("  ", show_word(w))
        if not words:
            # No traces found: explain why (none exist, or just none that short).
            sat, _ = solve(f"!({args.formula})" if args.negative else args.formula)
            if sat:
                print("   none within --max-len, try a larger value")
            else:
                print("   none exist:", "the formula is valid" if args.negative
                      else "the formula is unsatisfiable")
        return

    # ---- mode 2: one answer ----
    # For a negative example we ask about the negation: a word of !f violates f.
    query = f"!({args.formula})" if args.negative else args.formula
    sat, word = solve(query, args.kind, args.algo)
    if not sat:
        print("UNSATISFIABLE" if not args.negative else "no counterexample: the formula is valid")
        return
    u, v = word
    print("SATISFIABLE" if not args.negative else "counterexample found")
    print("word:", show(u), "(", show(v), ")^w")
    # Verify the answer with the checker, which does not use Spot or the automaton.
    print("independent check:", holds(parse(query), u, v))


if __name__ == "__main__":
    main()