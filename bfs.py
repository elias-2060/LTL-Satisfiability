"""Shortest accepting run lasso in an ordinary Büchi automaton, using BFS.

PLACE IN THE PIPELINE
    Automaton (one accepting set)  ->  **bfs.py**  ->  shortest lasso  ->  word

A run lasso is a path (prefix) followed by a closed walk (loop) that contains
an accepting state. Its length is |prefix| + |loop| edges. The loop may start
before the accepting state (Figure 1 of the lecture), so for every accepting
state f we try every state q as the loop entry and minimise

        dist(initial, q) + dist(q, f) + dist(f, q)

(for q = f the return trip must use at least one edge).

WHAT TO SAY IN THE PRESENTATION
    "This search gives the shortest example in terms of the automaton's run, which makes
    the traces easier to read. It is the slowest of the three because it runs a BFS from
    every accepting state. Note: the shortest RUN is not always the shortest WORD;
    finding the shortest word is NP-hard, so we do not claim that."
"""
from collections import deque

from tarjan import reachable_edges
from witness import shortest_path


def distances(adj, source):
    """BFS distances from source. adj: state -> list of successor states."""
    dist = {source: 0}              # the source is at distance 0
    queue = deque([source])
    while queue:
        v = queue.popleft()
        for w in adj.get(v, []):
            if w not in dist:        # first time reached = shortest distance (BFS property)
                dist[w] = dist[v] + 1
                queue.append(w)
    return dist                     # states that are not in dist cannot be reached


def shortest_lasso(aut):
    """Returns ((prefix, loop), number of reachable states) or (None, number)."""
    if aut.num_sets > 1:
        raise ValueError("this BFS needs an ordinary Büchi automaton (one accepting set)")

    # Build the plain graph twice: succ = forward, pred = backward (all edges reversed).
    # Searching in pred from f gives the distance FROM every state TO f.
    succ, pred = {}, {}
    for v in aut.edges:
        for e in reachable_edges(aut, v):
            succ.setdefault(v, []).append(e.target)
            pred.setdefault(e.target, []).append(v)

    from_init = distances(succ, aut.initial)       # dist(initial, q) for all reachable q
    # Accepting states among the reachable ones.
    accepting = [v for v in from_init
                 if aut.num_sets == 0 or any(0 in e.marks for e in reachable_edges(aut, v))]

    best = None                                   # (length, q, f)
    for f in accepting:
        from_f = distances(succ, f)               # dist(f, q)
        to_f = distances(pred, f)                 # dist(q, f)
        # shortest non-empty closed walk from f back to f:
        # one step to a successor t, then t -> f
        cycle_f = min((1 + to_f[t] for t in succ.get(f, []) if t in to_f), default=None)
        for q in from_init:                       # q = the state where the loop starts
            if q == f:
                if cycle_f is None:
                    continue                      # f is on no cycle
                total = from_init[q] + cycle_f
            elif q in to_f and q in from_f:       # q lies on a cycle through f
                total = from_init[q] + to_f[q] + from_f[q]
            else:
                continue                          # q and f are not on a common cycle
            if best is None or total < best[0]:
                best = (total, q, f)              # keep the smallest total length

    if best is None:
        return None, len(from_init)               # no accepting cycle: unsatisfiable
    _, q, f = best
    # Rebuild the actual paths for the best (q, f).
    prefix = shortest_path(aut, aut.initial, {q})
    loop = shortest_path(aut, q, {f}) + shortest_path(aut, f, {q}, nonempty=(q == f))
    return (prefix, loop), len(from_init)


# Only runs when started directly: python3 bfs.py 'F p'
if __name__ == "__main__":
    import sys
    from hoa import parse_hoa
    from translate import translate
    from witness import show, to_word

    aut = parse_hoa(translate(sys.argv[1], "ba"))
    result, visited = shortest_lasso(aut)
    print("states visited:", visited)
    if result is None:
        print("UNSATISFIABLE")
    else:
        prefix, loop = result
        u, v = to_word(aut, prefix, loop)
        print("SATISFIABLE, run lasso length", len(prefix) + len(loop))
        print("word:", show(u), "(", show(v), ")^w")