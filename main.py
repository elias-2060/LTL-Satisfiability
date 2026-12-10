import argparse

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
    aut = parse_hoa(translate(formula, kind))
    if algo == "tarjan":
        scc, _ = find_accepting_scc(aut)
        if scc is None:
            return False, None
        prefix, loop = build_lasso(aut, scc)
    elif algo == "ndfs":
        state, _ = find_accepting_state(aut)
        if state is None:
            return False, None
        prefix, loop = lasso_from_state(aut, state)
    else:
        result, _ = shortest_lasso(aut)
        if result is None:
            return False, None
        prefix, loop = result
    return True, to_word(aut, prefix, loop)


def main():
    ap = argparse.ArgumentParser(description="LTL satisfiability checker")
    ap.add_argument("formula")
    ap.add_argument("--kind", choices=["ba", "gba"], default="ba", help="automaton type")
    ap.add_argument("--algo", choices=["tarjan", "ndfs", "bfs"], default="tarjan",
                    help="search algorithm")
    ap.add_argument("--negative", action="store_true",
                    help="look for a word that violates the formula (checks !formula)")
    ap.add_argument("--traces", type=int, metavar="N",
                    help="list N distinct traces (satisfying, or violating with --negative)")
    ap.add_argument("--max-len", type=int, default=6,
                    help="with --traces: maximum run lasso length (default 6)")
    args = ap.parse_args()
    if args.algo in ("ndfs", "bfs") and args.kind == "gba":
        ap.error("ndfs and bfs only work with --kind ba")

    if args.traces:
        if args.kind == "gba":
            ap.error("--traces only works with --kind ba")
        words = generate(args.formula, args.traces, args.max_len, not args.negative)
        name = "violating" if args.negative else "satisfying"
        print(f"{len(words)} {name} trace(s):")
        for w in words:
            print("  ", show_word(w))
        if not words:
            sat, _ = solve(f"!({args.formula})" if args.negative else args.formula)
            if sat:
                print("   none within --max-len, try a larger value")
            else:
                print("   none exist:", "the formula is valid" if args.negative
                      else "the formula is unsatisfiable")
        return

    query = f"!({args.formula})" if args.negative else args.formula
    sat, word = solve(query, args.kind, args.algo)
    if not sat:
        print("UNSATISFIABLE" if not args.negative else "no counterexample: the formula is valid")
        return
    u, v = word
    print("SATISFIABLE" if not args.negative else "counterexample found")
    print("word:", show(u), "(", show(v), ")^w")
    print("independent check:", holds(parse(query), u, v))


if __name__ == "__main__":
    main()