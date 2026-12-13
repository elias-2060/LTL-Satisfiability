"""tarjan.py -- search 1: find an accepting SCC with Tarjan's algorithm.

PLACE IN THE PIPELINE
    Automaton  ->  **tarjan.py**  ->  an accepting SCC (or None)  ->  witness.py builds the word

THE IDEA (lecture notes, Section 1)
    The formula is satisfiable if and only if the automaton has a REACHABLE strongly
    connected component (SCC) that
        (a) contains a cycle, and
        (b) contains, on its internal transitions, every accepting set.
    An SCC is a group of states that can all reach each other.
    Why this is enough: if such an SCC exists, we walk from the start into it and then
    go around inside it forever, passing every accepting set again and again. That run
    is accepting. Conversely, an infinite run ends up inside one SCC forever, so an
    accepting run always lives inside an accepting SCC.

    Tarjan's algorithm finds all SCCs with ONE depth-first search.
    Works for ordinary AND generalized Büchi automata.

WHAT TO SAY IN THE PRESENTATION
    "Each state gets an index (the order in which the DFS reaches it) and a lowlink (the
    smallest index it can get back to). If lowlink equals index, the state is the root
    of an SCC and everything above it on the stack belongs to that SCC. After that we
    check every SCC for a cycle and for all accepting sets. We do not stop at the first
    accepting SCC: all SCCs are computed first (nested DFS, in contrast, stops early)."
"""
import sys

# The search is recursive. Python's default limit (about 1000 calls) would be too small
# for large automata, so we raise it.
sys.setrecursionlimit(100000)


def reachable_edges(aut, state):
    """Outgoing edges of a state, without edges whose label can never be true."""
    # aut.edges.get(state, []) gives an empty list for a state without transitions.
    # A label "f" means false: such a transition can never be used, so we skip it.
    # (This function is shared by all the other searches too.)
    return [e for e in aut.edges.get(state, []) if e.label != "f"]


def find_sccs(aut):
    """Tarjan's algorithm. Returns the SCCs reachable from the initial state."""
    index = {}       # state -> the order in which the DFS first reached it (0, 1, 2, ...)
    lowlink = {}     # state -> smallest index reachable from the state's DFS subtree
    on_stack = set() # the states that are on the stack right now (for fast "is it there?")
    stack = []       # the DFS stack: states that are visited but not yet put in an SCC
    sccs = []        # the finished SCCs, each one a set of states
    counter = [0]    # the next free index; a list so the inner function can change it

    def visit(v):
        """Depth-first search from state v."""
        index[v] = lowlink[v] = counter[0]   # v is new: its lowlink starts equal to its index
        counter[0] += 1
        stack.append(v)
        on_stack.add(v)

        for e in reachable_edges(aut, v):
            w = e.target                     # a successor of v
            if w not in index:
                # w was never visited: it is a tree edge of the DFS. Recurse, and afterwards
                # take over how far back w's subtree can reach.
                visit(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                # w was visited and is still on the stack, so it is in the same SCC as v
                # (a "back edge"). v can therefore reach back to w's index.
                lowlink[v] = min(lowlink[v], index[w])
            # else: w already belongs to a finished SCC, so it does not matter for v.

        if lowlink[v] == index[v]:           # v is the root of an SCC
            scc = set()
            while True:                      # pop the stack down to v: those states form the SCC
                w = stack.pop()
                on_stack.discard(w)
                scc.add(w)
                if w == v:
                    break
            sccs.append(scc)

    visit(aut.initial)                       # only states reachable from the start are explored
    return sccs


def is_accepting_scc(aut, scc):
    """A cycle exists (some edge inside the SCC) and every accepting set occurs on those edges."""
    seen_marks = set()     # accepting marks found on transitions INSIDE the SCC
    has_cycle = False      # becomes True if there is at least one transition inside the SCC
    for v in scc:
        for e in reachable_edges(aut, v):
            if e.target in scc:              # an internal transition: it starts and ends in the SCC
                has_cycle = True             # (inside an SCC, one such edge means a cycle exists)
                seen_marks |= e.marks        # collect its marks (|= adds them to the set)
    # Accepting: a cycle exists AND all marks 0 .. num_sets-1 were seen (>= means "superset of").
    # Marks on transitions that LEAVE the SCC do not count, because the run cannot repeat them.
    return has_cycle and seen_marks >= set(range(aut.num_sets))


def find_accepting_scc(aut):
    """Returns (accepting SCC or None, number of states visited)."""
    sccs = find_sccs(aut)
    visited = sum(len(s) for s in sccs)      # number of reachable states (every one is in some SCC)
    for scc in sccs:
        if is_accepting_scc(aut, scc):
            return scc, visited              # found: satisfiable
    return None, visited                     # none found: unsatisfiable


# Only runs when the file is started directly: python3 tarjan.py 'F p' [ba|gba]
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