import sys

sys.setrecursionlimit(100000)


def reachable_edges(aut, state):
    """Outgoing edges of a state, without edges whose label can never be true."""
    return [e for e in aut.edges.get(state, []) if e.label != "f"]


def find_sccs(aut):
    """Tarjan's algorithm. Returns the SCCs reachable from the initial state."""
    index = {}       # order in which states were first visited
    lowlink = {}     # smallest index reachable from the state's DFS subtree
    on_stack = set()
    stack = []
    sccs = []
    counter = [0]

    def visit(v):
        index[v] = lowlink[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        for e in reachable_edges(aut, v):
            w = e.target
            if w not in index:
                visit(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], index[w])

        if lowlink[v] == index[v]:           # v is the root of an SCC
            scc = set()
            while True:
                w = stack.pop()
                on_stack.discard(w)
                scc.add(w)
                if w == v:
                    break
            sccs.append(scc)

    visit(aut.initial)
    return sccs


def is_accepting_scc(aut, scc):
    """A cycle exists (some edge inside the SCC) and every accepting set occurs on those edges."""
    seen_marks = set()
    has_cycle = False
    for v in scc:
        for e in reachable_edges(aut, v):
            if e.target in scc:
                has_cycle = True
                seen_marks |= e.marks
    return has_cycle and seen_marks >= set(range(aut.num_sets))


def find_accepting_scc(aut):
    """Returns (accepting SCC or None, number of states visited)."""
    sccs = find_sccs(aut)
    visited = sum(len(s) for s in sccs)
    for scc in sccs:
        if is_accepting_scc(aut, scc):
            return scc, visited
    return None, visited


if __name__ == "__main__":
    from hoa import parse_hoa
    from translate import translate
    kind = sys.argv[2] if len(sys.argv) > 2 else "ba"
    aut = parse_hoa(translate(sys.argv[1], kind))
    scc, visited = find_accepting_scc(aut)
    print("states visited:", visited)
    if scc is None:
        print("UNSATISFIABLE")
    else:
        print("SATISFIABLE, accepting SCC:", sorted(scc))