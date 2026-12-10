"""Generate several different positive / negative example traces for a formula.

A trace is a lasso word  u v^omega  (prefix u, loop v), each letter being the
set of propositions that are true at that position.

  positive traces: words that satisfy the formula       (automaton of  phi)
  negative traces: words that violate the formula       (automaton of !phi)

Method
------
1. Translate the formula (or its negation) to an ordinary Buchi automaton.
2. Enumerate run lassos of the automaton by increasing total length
   |prefix| + |loop|: a path from the initial state (prefix), then a closed
   walk (loop) that contains an accepting state.
3. Every edge label stands for several letters; we enumerate all of them.
4. Many lassos describe the same infinite word (the automaton is
   nondeterministic, and  u v^w = u' v'^w  for different u, v). We reduce
   every word to a canonical form and keep each word only once.
5. Every word is verified by the independent checker (no automaton).

Words come out shortest first, so the first traces are the simplest ones.
"""
import sys
from itertools import combinations, product

from checker import holds
from hoa import parse_hoa
from parser import parse
from tarjan import find_accepting_scc, reachable_edges
from translate import translate
from witness import label_holds, show


# ---------- 1. Canonical form of a lasso word ----------

def canonical(u, v):
    """Shortest representation of the infinite word u v^w, as (tuple, tuple) of frozensets.

    u v^w can be written in many ways (v = ab ab, or u ending with the last letter
    of v ...). We make v primitive and move as much of u as possible into the loop.
    """
    u = [frozenset(x) for x in u]
    v = [frozenset(x) for x in v]
    n = len(v)
    for p in range(1, n + 1):                  # primitive root of v
        if n % p == 0 and v[:p] * (n // p) == v:
            v = v[:p]
            break
    while u and u[-1] == v[-1]:                # rotate the loop backwards over u
        v = [u.pop()] + v[:-1]
    return tuple(u), tuple(v)


def word_size(word):
    u, v = word
    return len(u) + len(v)


# ---------- 2. Letters of an edge label ----------

def letters_for(label, atoms):
    """All letters (frozensets of true propositions) satisfying an edge label,
    fewest true propositions first."""
    n = len(atoms)
    for size in range(n + 1):
        for true_ones in combinations(range(n), size):
            valuation = [i in true_ones for i in range(n)]
            if label_holds(label, valuation):
                yield frozenset(atoms[i] for i in true_ones)


# ---------- 3. Enumerating run lassos ----------

def _is_accepting(edge, aut):
    return aut.num_sets == 0 or 0 in edge.marks


def _paths(aut, start, length):
    """All edge sequences of exactly `length` edges starting in `start`."""
    if length == 0:
        yield []
        return
    for e in reachable_edges(aut, start):
        for rest in _paths(aut, e.target, length - 1):
            yield [e] + rest


def _loops(aut, state, length, cache):
    """All closed walks of `length` edges from `state` that contain an accepting edge/state."""
    key = (state, length)
    if key not in cache:
        found = []
        for path in _paths(aut, state, length):
            if path[-1].target == state and any(_is_accepting(e, aut) for e in path):
                found.append(path)
        cache[key] = found
    return cache[key]


def _lassos_of_size(aut, k, cache):
    """All (prefix edges, loop edges) with |prefix| + |loop| = k."""
    for loop_len in range(1, k + 1):
        prefix_len = k - loop_len
        for prefix in _paths(aut, aut.initial, prefix_len):
            entry = prefix[-1].target if prefix else aut.initial
            for loop in _loops(aut, entry, loop_len, cache):
                yield prefix, loop


def iter_words(aut, max_len):
    """Yield distinct accepted words (u, v) in canonical form, shortest first.

    Only words with a run lasso of at most max_len edges are found. Since the
    canonical form is never longer than the lasso, sizes are non-decreasing
    only per lasso length; use sorted() if the exact order matters.
    """
    seen = set()
    cache = {}
    for k in range(1, max_len + 1):
        for prefix, loop in _lassos_of_size(aut, k, cache):
            choices = [list(letters_for(e.label, aut.atoms)) for e in prefix + loop]
            for letters in product(*choices):
                u, v = letters[:len(prefix)], letters[len(prefix):]
                word = canonical(u, v)
                if word not in seen:
                    seen.add(word)
                    yield word


# ---------- 4. Public interface ----------

def generate(formula, count=5, max_len=6, positive=True, kind="ba"):
    """Returns a list of at most `count` distinct words (u, v), each verified.

    positive=True : words satisfying the formula
    positive=False: words violating the formula (satisfying its negation)
    """
    query = formula if positive else f"!({formula})"
    aut = parse_hoa(translate(query, kind))
    parsed = parse(formula)
    result = []
    for word in iter_words(aut, max_len):
        u, v = word
        if holds(parsed, u, v) != positive:          # independent check
            raise AssertionError(f"bad trace {show(u)} ( {show(v)} )^w for {formula}")
        result.append(word)
        if len(result) == count:
            break
    return result


def show_word(word):
    u, v = word
    prefix = show(u) + " " if u else ""
    return f"{prefix}( {show(v)} )^w"


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Generate positive/negative traces of an LTL formula")
    ap.add_argument("formula")
    ap.add_argument("-n", "--count", type=int, default=5, help="number of traces per kind")
    ap.add_argument("--max-len", type=int, default=6, help="maximum run lasso length")
    ap.add_argument("--which", choices=["positive", "negative", "both"], default="both")
    args = ap.parse_args()

    for positive in (True, False):
        if args.which == ("negative" if positive else "positive"):
            continue
        name = "satisfying" if positive else "violating"
        words = generate(args.formula, args.count, args.max_len, positive)
        print(f"{len(words)} {name} trace(s):")
        for w in words:
            print("  ", show_word(w))
        if not words:
            query = args.formula if positive else f"!({args.formula})"
            scc, _ = find_accepting_scc(parse_hoa(translate(query)))
            if scc is None:
                print("   none exist:", "the formula is unsatisfiable" if positive
                      else "the formula is valid")
            else:
                print("   none within the length bound, try a larger --max-len")
