"""Nested depth-first search for an accepting cycle (ordinary Büchi automata).

Blue search: ordinary DFS from the initial state.
Red search:  when the blue search is done with an accepting state s (post-order),
             start a second DFS from s. If it reaches a state that is still on the
             blue stack ("cyan"), the stack path to it plus the red path form a
             cycle through s, so s is an accepting state on a cycle.
Red states are never searched again: no later red search needs to enter them.
"""
import sys

from tarjan import reachable_edges
from witness import shortest_path

sys.setrecursionlimit(100000)


def find_accepting_state(aut):
    """Returns (accepting state on a reachable cycle or None, number of states visited)."""
    if aut.num_sets > 1:
        raise ValueError("nested DFS needs an ordinary Büchi automaton (one accepting set)")

    def accepting(v):
        # state-based acceptance: the state's mark sits on all its outgoing edges
        return aut.num_sets == 0 or any(0 in e.marks for e in reachable_edges(aut, v))

    blue, cyan, red = set(), set(), set()
    found = []

    def dfs_red(v):
        red.add(v)
        for e in reachable_edges(aut, v):
            t = e.target
            if t in cyan:                  # t is on the blue stack: cycle through the seed
                return True
            if t not in red and dfs_red(t):
                return True
        return False

    def dfs_blue(s):
        blue.add(s)
        cyan.add(s)
        for e in reachable_edges(aut, s):
            if e.target not in blue and dfs_blue(e.target):
                return True
        if accepting(s) and dfs_red(s):
            found.append(s)
            return True
        cyan.discard(s)
        return False

    dfs_blue(aut.initial)
    return (found[0] if found else None), len(blue | red)


def lasso_from_state(aut, s):
    """Prefix: shortest path initial -> s. Loop: shortest non-empty path s -> s."""
    prefix = shortest_path(aut, aut.initial, {s})
    loop = shortest_path(aut, s, {s}, nonempty=True)
    return prefix, loop


if __name__ == "__main__":
    from hoa import parse_hoa
    from translate import translate
    from witness import show, to_word

    aut = parse_hoa(translate(sys.argv[1], "ba"))
    s, visited = find_accepting_state(aut)
    print("states visited:", visited)
    if s is None:
        print("UNSATISFIABLE")
    else:
        u, v = to_word(aut, *lasso_from_state(aut, s))
        print("SATISFIABLE")
        print("word:", show(u), "(", show(v), ")^w")