"""witness.py -- turns an accepting SCC into a concrete example word  u v^omega.

PLACE IN THE PIPELINE
    tarjan.py (accepting SCC)  ->  **witness.py**  ->  word (u, v)  ->  checker.py verifies it

THE IDEA
    A "lasso" is a path through the automaton: a PREFIX from the initial state into the
    SCC, followed by a LOOP that goes around inside the SCC forever. The loop must pass
    every accepting set at least once. Reading the letters on the edges of prefix and loop
    gives the infinite word  u v v v ...  (written u v^omega) that satisfies the formula.

    There are three steps:
        1. find paths in the automaton (BFS)             -> shortest_path, build_lasso
        2. replace every edge label by a concrete letter -> label_holds, letter_for, to_word
        3. glue it together                              -> find_word

WHAT TO SAY IN THE PRESENTATION
    "Tarjan only tells us THAT a formula is satisfiable. To get an example, we build the
    prefix with a breadth-first search, then extend a loop so that it touches every
    accepting set, and then close it. Finally we pick, for each edge, a letter that makes
    its label true."
"""
import re                                   # regular expressions (used to translate labels)
from collections import deque               # a queue with fast pop from the left (for BFS)
from itertools import combinations          # all subsets of a given size (used in letter_for)

from tarjan import find_accepting_scc, reachable_edges


# ---------- 1. Paths in the automaton ----------

def shortest_path(aut, start, goals, allowed=None, nonempty=False):
    """BFS. Returns a list of (source, edge) from start to the nearest state in goals.

    allowed: if given, only these states may be used.
    nonempty: if True, the path must contain at least one edge.
    Returns None if there is no such path.
    """
    # If we already stand on a goal and an empty path is fine, the path is just [].
    if not nonempty and start in goals:
        return []
    # parent remembers, for every discovered state, how we got there. It is also the
    # "visited" set. The start has no parent (None).
    parent = {start: None}          # state -> (previous state, edge used)
    queue = deque([start])          # BFS queue: states whose successors we still must look at
    while queue:
        v = queue.popleft()         # take the oldest state: BFS visits states by distance
        for e in reachable_edges(aut, v):
            w = e.target
            if allowed is not None and w not in allowed:
                continue            # not allowed to leave the allowed set (e.g. the SCC)
            if w in goals:           # reached a goal through at least one edge
                # Rebuild the path backwards by following the parent pointers to the start.
                path = [(v, e)]
                while parent[v] is not None:
                    v, edge = parent[v]
                    path.append((v, edge))
                path.reverse()       # we collected it end-to-start, so turn it around
                return path
            if w not in parent:      # first time we see w: remember how we got here
                parent[w] = (v, e)
                queue.append(w)
    return None                      # the queue ran empty: no goal can be reached


def build_lasso(aut, scc):
    """Returns (prefix, loop): lists of (source, edge), prefix from the initial state
    to the SCC, loop a closed walk inside the SCC covering all accepting sets."""
    # Prefix: initial state -> nearest state of the SCC.
    prefix = shortest_path(aut, aut.initial, scc)
    # entry = the state where the prefix ends (= where the loop starts). If the prefix is
    # empty, the initial state itself is already in the SCC.
    entry = prefix[-1][1].target if prefix else aut.initial

    # Loop: for each accepting set, walk to an internal edge carrying that mark, take it.
    loop, current = [], entry       # the loop so far, and the state we are standing in
    covered = set()                 # accepting marks that the loop already contains
    for mark in range(aut.num_sets):
        if mark in covered:          # an edge already in the loop carries this mark
            continue
        # All states inside the SCC that have an internal edge with this mark.
        carriers = {v for v in scc for e in reachable_edges(aut, v)
                    if e.target in scc and mark in e.marks}
        # Walk (inside the SCC only) from where we are to the nearest such state.
        path = shortest_path(aut, current, carriers, allowed=scc)
        loop += path
        v = path[-1][1].target if path else current   # the state where that walk ended
        # take an internal edge from v carrying the mark
        edge = next(e for e in reachable_edges(aut, v) if e.target in scc and mark in e.marks)
        loop.append((v, edge))
        current = edge.target
        # Recompute which marks the loop contains now (extra marks may come "for free").
        covered |= {m for _, e in loop for m in e.marks}

    # Close the walk (it must contain at least one edge, also when there are no marks).
    # nonempty=not loop: if the loop is still empty we need at least one edge to make a cycle.
    back = shortest_path(aut, current, {entry}, allowed=scc, nonempty=not loop)
    loop += back
    return prefix, loop


# ---------- 2. Edge labels -> letters ----------

def label_holds(label, valuation):
    """Spot label such as 't', '0', '!1', '0&!1', '0|1' under valuation (list of bools)."""
    # We translate Spot's label syntax into a Python expression and evaluate it.
    # Example: '0&!1'  ->  'v[0] and not v[1]'   (v is the valuation: v[i] = proposition i is true)
    expr = re.sub(r"\bt\b", "True", label)                       # 't' (true)  -> True
    expr = re.sub(r"\bf\b", "False", expr)                       # 'f' (false) -> False
    expr = re.sub(r"\d+", lambda m: f"v[{m.group()}]", expr)    # '0' -> 'v[0]'
    expr = expr.replace("!", " not ").replace("&", " and ").replace("|", " or ")
    # SAFETY: eval runs text as code, so first check that the text only consists of the
    # allowed pieces (v[number], True, False, not, and, or, brackets, spaces).
    # Anything else (such as a function call) is refused.
    if not re.fullmatch(r"(v\[\d+\]|True|False|not|and|or|\(|\)|\s)*", expr):
        raise ValueError(f"unexpected label: {label}")
    # Second protection: no builtin functions are available inside the eval ({"__builtins__": {}}).
    return eval(expr, {"__builtins__": {}}, {"v": valuation})


def letter_for(label, atoms):
    """A letter (set of true propositions) satisfying the label. Prefers few true propositions."""
    # Try the subsets of propositions in order of size: first {}, then all single ones, ...
    # The first subset that makes the label true is returned, so the letters stay small.
    for size in range(len(atoms) + 1):
        for true_ones in combinations(range(len(atoms)), size):
            valuation = [i in true_ones for i in range(len(atoms))]   # True for the chosen ones
            if label_holds(label, valuation):
                return {atoms[i] for i in true_ones}   # the letter = set of true proposition names
    raise ValueError(f"label cannot be satisfied: {label}")


def to_word(aut, prefix, loop):
    # One letter per edge of the prefix (u) and per edge of the loop (v).
    u = [letter_for(e.label, aut.atoms) for _, e in prefix]
    v = [letter_for(e.label, aut.atoms) for _, e in loop]
    return u, v


def show(word):
    """[{'p'}, set()] -> '{p} {}'"""
    return " ".join("{" + ",".join(sorted(l)) + "}" for l in word)


# ---------- 3. Everything together ----------

def find_word(aut):
    """Returns (u, v) with u v^omega accepted by the automaton, or None."""
    scc, _ = find_accepting_scc(aut)         # step 1: Tarjan
    if scc is None:
        return None                          # no accepting SCC -> unsatisfiable, no word
    prefix, loop = build_lasso(aut, scc)     # step 2: the lasso of edges
    return to_word(aut, prefix, loop)        # step 3: the letters


# Only runs when started directly: python3 witness.py 'F p' [ba|gba]
if __name__ == "__main__":
    import sys
    from hoa import parse_hoa
    from translate import translate
    kind = sys.argv[2] if len(sys.argv) > 2 else "ba"
    aut = parse_hoa(translate(sys.argv[1], kind))
    word = find_word(aut)
    if word is None:
        print("UNSATISFIABLE")
    else:
        u, v = word
        print("SATISFIABLE")
        print("word:", show(u), "(", show(v), ")^w")