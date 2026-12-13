"""Nested depth-first search for an accepting cycle (ordinary Büchi automata).

PLACE IN THE PIPELINE
    Automaton (one accepting set)  ->  **ndfs.py**  ->  accepting state on a cycle  ->  word

Blue search: ordinary DFS from the initial state.
Red search:  when the blue search is done with an accepting state s (post-order),
             start a second DFS from s. If it reaches a state that is still on the
             blue stack ("cyan"), the stack path to it plus the red path form a
             cycle through s, so s is an accepting state on a cycle.
Red states are never searched again: no later red search needs to enter them.

THE THREE COLOURS
    cyan = on the current blue DFS stack    (we are still "inside" it)
    blue = visited by the blue search       (cyan states are also blue)
    red  = visited by a red search

WHAT TO SAY IN THE PRESENTATION
    "Nested DFS needs only a few sets of states and no SCC bookkeeping, and it stops as soon
    as it finds one accepting cycle, so it is the fastest on satisfiable formulas. The price
    is that the word it gives is not the shortest, and it only works for ordinary Büchi
    automata (one accepting set), so we reject generalized automata."
"""
import sys

from tarjan import reachable_edges
from witness import shortest_path

sys.setrecursionlimit(100000)       # the DFS is recursive: allow deep recursion


def find_accepting_state(aut):
    """Returns (accepting state on a reachable cycle or None, number of states visited)."""
    # Nested DFS only knows ONE accepting set, so more than one is refused.
    if aut.num_sets > 1:
        raise ValueError("nested DFS needs an ordinary Büchi automaton (one accepting set)")

    def accepting(v):
        # state-based acceptance: the state's mark sits on all its outgoing edges
        # num_sets == 0 means "no acceptance condition": every state counts as accepting.
        return aut.num_sets == 0 or any(0 in e.marks for e in reachable_edges(aut, v))

    blue, cyan, red = set(), set(), set()   # the three colours (see header)
    found = []                              # will hold the accepting state, if one is found

    def dfs_red(v):
        # Second search, started from an accepting state. It looks for a way back to the stack.
        red.add(v)
        for e in reachable_edges(aut, v):
            t = e.target
            if t in cyan:                  # t is on the blue stack: cycle through the seed
                return True                # (the seed is on the stack too, so it reaches t, and t reaches the seed)
            if t not in red and dfs_red(t):
                return True
        return False

    def dfs_blue(s):
        # First search: a normal DFS, but the accepting check happens AFTER the successors.
        blue.add(s)
        cyan.add(s)                        # s is now on the stack
        for e in reachable_edges(aut, s):
            if e.target not in blue and dfs_blue(e.target):
                return True                # a cycle was found deeper: stop everything
        # Post-order: all successors are done. If s is accepting, look for a cycle through it.
        if accepting(s) and dfs_red(s):
            found.append(s)
            return True
        cyan.discard(s)                    # s leaves the stack
        return False

    dfs_blue(aut.initial)
    # The number of visited states is the union of the blue and red states.
    return (found[0] if found else None), len(blue | red)


def lasso_from_state(aut, s):
    """Prefix: shortest path initial -> s. Loop: shortest non-empty path s -> s."""
    prefix = shortest_path(aut, aut.initial, {s})
    loop = shortest_path(aut, s, {s}, nonempty=True)   # nonempty: s -> s must use an edge
    return prefix, loop


# Only runs when started directly: python3 ndfs.py 'F p'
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