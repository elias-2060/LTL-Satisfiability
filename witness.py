import re
from collections import deque
from itertools import combinations

from tarjan import find_accepting_scc, reachable_edges


# ---------- 1. Paths in the automaton ----------

def shortest_path(aut, start, goals, allowed=None, nonempty=False):
    """BFS. Returns a list of (source, edge) from start to the nearest state in goals.

    allowed: if given, only these states may be used.
    nonempty: if True, the path must contain at least one edge.
    Returns None if there is no such path.
    """
    if not nonempty and start in goals:
        return []
    parent = {start: None}          # state -> (previous state, edge used)
    queue = deque([start])
    while queue:
        v = queue.popleft()
        for e in reachable_edges(aut, v):
            w = e.target
            if allowed is not None and w not in allowed:
                continue
            if w in goals:           # reached a goal through at least one edge
                path = [(v, e)]
                while parent[v] is not None:
                    v, edge = parent[v]
                    path.append((v, edge))
                path.reverse()
                return path
            if w not in parent:
                parent[w] = (v, e)
                queue.append(w)
    return None


def build_lasso(aut, scc):
    """Returns (prefix, loop): lists of (source, edge), prefix from the initial state
    to the SCC, loop a closed walk inside the SCC covering all accepting sets."""
    # Prefix: initial state -> nearest state of the SCC.
    prefix = shortest_path(aut, aut.initial, scc)
    entry = prefix[-1][1].target if prefix else aut.initial

    # Loop: for each accepting set, walk to an internal edge carrying that mark, take it.
    loop, current = [], entry
    covered = set()
    for mark in range(aut.num_sets):
        if mark in covered:          # an edge already in the loop carries this mark
            continue
        carriers = {v for v in scc for e in reachable_edges(aut, v)
                    if e.target in scc and mark in e.marks}
        path = shortest_path(aut, current, carriers, allowed=scc)
        loop += path
        v = path[-1][1].target if path else current
        # take an internal edge from v carrying the mark
        edge = next(e for e in reachable_edges(aut, v) if e.target in scc and mark in e.marks)
        loop.append((v, edge))
        current = edge.target
        covered |= {m for _, e in loop for m in e.marks}

    # Close the walk (it must contain at least one edge, also when there are no marks).
    back = shortest_path(aut, current, {entry}, allowed=scc, nonempty=not loop)
    loop += back
    return prefix, loop


# ---------- 2. Edge labels -> letters ----------

def label_holds(label, valuation):
    """Spot label such as 't', '0', '!1', '0&!1', '0|1' under valuation (list of bools)."""
    expr = re.sub(r"\bt\b", "True", label)
    expr = re.sub(r"\bf\b", "False", expr)
    expr = re.sub(r"\d+", lambda m: f"v[{m.group()}]", expr)
    expr = expr.replace("!", " not ").replace("&", " and ").replace("|", " or ")
    if not re.fullmatch(r"(v\[\d+\]|True|False|not|and|or|\(|\)|\s)*", expr):
        raise ValueError(f"unexpected label: {label}")
    return eval(expr, {"__builtins__": {}}, {"v": valuation})


def letter_for(label, atoms):
    """A letter (set of true propositions) satisfying the label. Prefers few true propositions."""
    for size in range(len(atoms) + 1):
        for true_ones in combinations(range(len(atoms)), size):
            valuation = [i in true_ones for i in range(len(atoms))]
            if label_holds(label, valuation):
                return {atoms[i] for i in true_ones}
    raise ValueError(f"label cannot be satisfied: {label}")


def to_word(aut, prefix, loop):
    u = [letter_for(e.label, aut.atoms) for _, e in prefix]
    v = [letter_for(e.label, aut.atoms) for _, e in loop]
    return u, v


def show(word):
    """[{'p'}, set()] -> '{p} {}'"""
    return " ".join("{" + ",".join(sorted(l)) + "}" for l in word)


# ---------- 3. Everything together ----------

def find_word(aut):
    """Returns (u, v) with u v^omega accepted by the automaton, or None."""
    scc, _ = find_accepting_scc(aut)
    if scc is None:
        return None
    prefix, loop = build_lasso(aut, scc)
    return to_word(aut, prefix, loop)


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