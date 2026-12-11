"""Benchmark: the search algorithms and both automaton types on growing formula families.

For every formula the translation (Spot) is done once per automaton type. Then each
search is timed on the resulting automaton:

    tarjan / ba    Tarjan's SCC search, ordinary Büchi automaton
    tarjan / gba   Tarjan's SCC search, generalized Büchi automaton
    ndfs   / ba    nested DFS, ordinary Büchi automaton
    bfs    / ba    shortest accepting run lasso, ordinary Büchi automaton

Columns of the output:
    states, edges   size of the automaton Spot built
    visited         states the search looked at
    decide_ms       time to decide satisfiable / unsatisfiable (best of a few runs)
    total_ms        time to decide AND build the lasso
    word_len        |prefix| + |loop| of the word found (one letter per edge)
    checked         the word satisfies the formula (independent checker)

Usage:
    python3 benchmark.py                          all families, sizes 1..4
    python3 benchmark.py --max-n 6 --plot         bigger, and draw charts (needs matplotlib)
    python3 benchmark.py --family gf_conj         only one family
    python3 benchmark.py --formula 'F p' 'G (r -> F g)'     your own formulas
"""
import argparse
import csv
import time

from bfs import shortest_lasso
from checker import holds
from hoa import parse_hoa
from ndfs import find_accepting_state, lasso_from_state
from parser import parse
from tarjan import find_accepting_scc
from translate import translate
from witness import build_lasso, to_word


# ---------- formula families ----------

def props(n):
    return [f"p{i}" for i in range(1, n + 1)]


def gf_conj(n):          # G F p1 & ... & G F pn            (n accepting sets)
    return " & ".join(f"G F {p}" for p in props(n))


def f_conj(n):           # F p1 & ... & F pn                (subset construction: 2^n states)
    return " & ".join(f"F {p}" for p in props(n))


def until_chain(n):      # p1 U (p2 U (... U pn))
    ps = props(n)
    s = ps[-1]
    for p in reversed(ps[:-1]):
        s = f"({p} U {s})"
    return s


def x_chain(n):          # X X ... X p1                     (a path of n+1 states)
    return "X " * n + "p1"


def response_chain(n):   # G (p1 -> F p2) & G (p2 -> F p3) & ... & F p1
    ps = props(n)
    parts = [f"G ({a} -> F {b})" for a, b in zip(ps, ps[1:])] + ["F p1"]
    return " & ".join(parts)


def unsat_gf(n):         # G F p1 & ... & G F pn & F G !p1  (unsatisfiable: whole automaton is searched)
    return gf_conj(n) + " & F G !p1"


FAMILIES = {
    "gf_conj": gf_conj,
    "f_conj": f_conj,
    "until_chain": until_chain,
    "x_chain": x_chain,
    "response_chain": response_chain,
    "unsat_gf": unsat_gf,
}

# (algorithm, automaton kind)
CONFIGS = [("tarjan", "ba"), ("tarjan", "gba"), ("ndfs", "ba"), ("bfs", "ba")]


# ---------- the algorithms, as (decide, full) pairs ----------
# decide(aut) -> (found?, visited)      full(aut) -> (lasso or None, visited)

def tarjan_decide(aut):
    scc, visited = find_accepting_scc(aut)
    return scc is not None, visited


def tarjan_full(aut):
    scc, visited = find_accepting_scc(aut)
    return (build_lasso(aut, scc) if scc is not None else None), visited


def ndfs_decide(aut):
    state, visited = find_accepting_state(aut)
    return state is not None, visited


def ndfs_full(aut):
    state, visited = find_accepting_state(aut)
    return (lasso_from_state(aut, state) if state is not None else None), visited


def bfs_full(aut):
    return shortest_lasso(aut)           # (lasso or None, visited)


def bfs_decide(aut):
    lasso, visited = shortest_lasso(aut)
    return lasso is not None, visited


ALGORITHMS = {
    "tarjan": (tarjan_decide, tarjan_full),
    "ndfs": (ndfs_decide, ndfs_full),
    "bfs": (bfs_decide, bfs_full),
}


# ---------- measuring ----------

def best_time(fn, repeat):
    """Runs fn up to `repeat` times (once if it is slow); returns (best seconds, last result)."""
    best, result = None, None
    for _ in range(repeat):
        start = time.perf_counter()
        result = fn()
        elapsed = time.perf_counter() - start
        best = elapsed if best is None else min(best, elapsed)
        if elapsed > 1.0:
            break
    return best, result


def measure(family, n, formula, repeat=5, max_states=2000):
    """Returns a list of result rows (dicts), one per configuration."""
    tree = parse(formula)
    automata = {}
    for kind in ("ba", "gba"):
        start = time.perf_counter()
        text = translate(formula, kind)
        translate_ms = (time.perf_counter() - start) * 1000
        aut = parse_hoa(text)
        automata[kind] = (aut, translate_ms)

    rows = []
    for algo, kind in CONFIGS:
        aut, translate_ms = automata[kind]
        row = {"family": family, "n": n, "formula": formula, "algo": algo, "kind": kind,
               "states": len(aut.edges), "edges": sum(len(e) for e in aut.edges.values()),
               "translate_ms": round(translate_ms, 1)}
        if row["states"] > max_states:
            row["note"] = "skipped: automaton too large"
            rows.append(row)
            continue
        decide, full = ALGORITHMS[algo]
        t_decide, (found, visited) = best_time(lambda: decide(aut), repeat)
        t_total, (lasso, _) = best_time(lambda: full(aut), repeat)
        row.update(satisfiable=found, visited=visited,
                   decide_ms=round(t_decide * 1000, 3), total_ms=round(t_total * 1000, 3))
        if lasso is not None:
            u, v = to_word(aut, *lasso)
            row["word_len"] = len(u) + len(v)
            row["checked"] = holds(tree, u, v)
        rows.append(row)
    return rows


def print_rows(rows):
    header = (f"{'family':15}{'n':>3} {'search':12}{'states':>7}{'edges':>7}{'visited':>8}"
              f"{'decide_ms':>11}{'total_ms':>10}{'sat':>5}{'word':>5}  checked")
    print(header)
    for r in rows:
        if "note" in r:
            print(f"{r['family']:15}{r['n']:>3} {r['algo'] + '/' + r['kind']:12}{r['states']:>7}"
                  f"{r['edges']:>7}  {r['note']}")
            continue
        print(f"{r['family']:15}{r['n']:>3} {r['algo'] + '/' + r['kind']:12}{r['states']:>7}"
              f"{r['edges']:>7}{r['visited']:>8}{r['decide_ms']:>11.3f}{r['total_ms']:>10.3f}"
              f"{str(r['satisfiable']):>5}{r.get('word_len', ''):>5}  {r.get('checked', '')}")


def check_rows(rows):
    """All searches must agree on each formula, and every word must pass the checker."""
    problems = []
    by_formula = {}
    for r in rows:
        if "note" in r:
            continue
        by_formula.setdefault(r["formula"], []).append(r)
        if r.get("checked") is False:
            problems.append(f"word of {r['algo']}/{r['kind']} fails the checker: {r['formula']}")
    for formula, group in by_formula.items():
        if len({r["satisfiable"] for r in group}) > 1:
            problems.append(f"searches disagree on: {formula}")
        lengths = {(r["algo"], r["kind"]): r.get("word_len") for r in group}
        bfs_len = lengths.get(("bfs", "ba"))
        if bfs_len is not None:
            for key in (("tarjan", "ba"), ("ndfs", "ba")):
                if lengths.get(key) is not None and bfs_len > lengths[key]:
                    problems.append(f"BFS word longer than {key[0]} on: {formula}")
    return problems


def write_csv(rows, path):
    fields = ["family", "n", "formula", "algo", "kind", "states", "edges", "translate_ms",
              "visited", "decide_ms", "total_ms", "satisfiable", "word_len", "checked", "note"]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def plot(rows, prefix):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed: run  pip install matplotlib  to get charts")
        return
    families = sorted({r["family"] for r in rows})
    for metric, ylabel, log in (("decide_ms", "time to decide (ms)", True),
                                ("word_len", "word length (edges)", False)):
        fig, axes = plt.subplots(1, len(families), figsize=(4 * len(families), 3.5), squeeze=False)
        for ax, family in zip(axes[0], families):
            for algo, kind in CONFIGS:
                pts = sorted((r["n"], r[metric]) for r in rows
                             if r["family"] == family and r["algo"] == algo and r["kind"] == kind
                             and metric in r)
                if pts:
                    ax.plot(*zip(*pts), marker="o", label=f"{algo}/{kind}")
            ax.set_title(family)
            ax.set_xlabel("n")
            ax.set_ylabel(ylabel)
            if log:
                ax.set_yscale("log")
        axes[0][0].legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(f"{prefix}_{metric}.png", dpi=150)
        plt.close(fig)
        print(f"saved {prefix}_{metric}.png")


def main():
    ap = argparse.ArgumentParser(description="Benchmark the LTL satisfiability searches")
    ap.add_argument("--family", choices=sorted(FAMILIES), action="append",
                    help="family to run (repeatable); default: all")
    ap.add_argument("--max-n", type=int, default=4, help="largest size n (default 4)")
    ap.add_argument("--repeat", type=int, default=5, help="timing repetitions (best is kept)")
    ap.add_argument("--max-states", type=int, default=2000,
                    help="skip automata with more states than this (default 2000)")
    ap.add_argument("--formula", nargs="+", help="benchmark these formulas instead of the families")
    ap.add_argument("--csv", default="benchmark_results.csv", help="output file (default benchmark_results.csv)")
    ap.add_argument("--plot", action="store_true", help="also draw charts (needs matplotlib)")
    args = ap.parse_args()

    jobs = []
    if args.formula:
        jobs = [("custom", i, f) for i, f in enumerate(args.formula, 1)]
    else:
        for name in args.family or sorted(FAMILIES):
            jobs += [(name, n, FAMILIES[name](n)) for n in range(1, args.max_n + 1)]

    rows = []
    for family, n, formula in jobs:
        print(f"-- {family} n={n}: {formula}", flush=True)
        rows += measure(family, n, formula, args.repeat, args.max_states)
    print()
    print_rows(rows)

    problems = check_rows(rows)
    print()
    print("consistency checks: all searches agree, all words verified, BFS never longer"
          if not problems else "PROBLEMS:\n  " + "\n  ".join(problems))
    write_csv(rows, args.csv)
    print(f"saved {args.csv}")
    if args.plot:
        plot(rows, args.csv.rsplit(".", 1)[0])


if __name__ == "__main__":
    main()