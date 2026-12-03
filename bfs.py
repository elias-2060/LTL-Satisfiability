"""Shortest accepting run lasso in an ordinary Büchi automaton, using BFS.

A run lasso is a path (prefix) followed by a closed walk (loop) that contains
an accepting state. Its length is |prefix| + |loop| edges. The loop may start
before the accepting state (Figure 1 of the lecture), so for every accepting
state f we try every state q as the loop entry and minimise

        dist(initial, q) + dist(q, f) + dist(f, q)

(for q = f the return trip must use at least one edge).
"""
from collections import deque

from tarjan import reachable_edges
from witness import shortest_path


def distances(adj, source):
    """BFS distances from source. adj: state -> list of successor states."""
    dist = {source: 0}
    queue = deque([source])
    while queue:
        v = queue.popleft()
        for w in adj.get(v, []):
            if w not in dist:
                dist[w] = dist[v] + 1
                queue.append(w)
    return dist


def shortest_lasso(aut):
    """Returns ((prefix, loop), number of reachable states) or (None, number)."""
    if aut.num_sets > 1:
        raise ValueError("this BFS needs an ordinary Büchi automaton (one accepting set)")

    succ, pred = {}, {}
    for v in aut.edges:
        for e in reachable_edges(aut, v):
            succ.setdefault(v, []).append(e.target)
            pred.setdefault(e.target, []).append(v)

    from_init = distances(succ, aut.initial)
    accepting = [v for v in from_init
                 if aut.num_sets == 0 or any(0 in e.marks for e in reachable_edges(aut, v))]

    best = None                                   # (length, q, f)
    for f in accepting:
        from_f = distances(succ, f)               # dist(f, q)
        to_f = distances(pred, f)                 # dist(q, f)
        # shortest non-empty closed walk from f back to f
        cycle_f = min((1 + to_f[t] for t in succ.get(f, []) if t in to_f), default=None)
        for q in from_init:
            if q == f:
                if cycle_f is None:
                    continue
                total = from_init[q] + cycle_f
            elif q in to_f and q in from_f:
                total = from_init[q] + to_f[q] + from_f[q]
            else:
                continue
            if best is None or total < best[0]:
                best = (total, q, f)

    if best is None:
        return None, len(from_init)
    _, q, f = best
    prefix = shortest_path(aut, aut.initial, {q})
    loop = shortest_path(aut, q, {f}) + shortest_path(aut, f, {q}, nonempty=(q == f))
    return (prefix, loop), len(from_init)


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