"""The BFS lasso must be accepting, and as short as a brute-force search over all lassos."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from automaton import Automaton, Edge
from bfs import shortest_lasso
from ndfs import find_accepting_state, lasso_from_state
from tarjan import find_accepting_scc
from witness import build_lasso


def random_automaton(rng):
    n = rng.randint(1, 5)
    edges = {}
    for s in range(n):
        marks = frozenset({0}) if rng.random() < 0.3 else frozenset()
        edges[s] = [Edge(rng.randrange(n), "t", marks) for _ in range(rng.randint(0, 3))]
    return Automaton(["p"], 0, 1, edges)


def brute_force(aut):
    """Smallest |prefix|+|loop| over ALL accepting run lassos (edge sequences up to length 2n)."""
    n = len(aut.edges)
    best = None

    def extend(states, edge_list):
        nonlocal best
        length = len(edge_list)
        last = states[-1]
        for i in range(length):                       # loop entry: state at position i
            if states[i] == last and any(0 in e.marks for e in edge_list[i:]):
                best = length if best is None else min(best, length)
        if length < 2 * n:
            for e in aut.edges[last]:
                extend(states + [e.target], edge_list + [e])

    extend([aut.initial], [])
    return best


def is_run(aut, prefix, loop):
    """Prefix and loop are connected edge sequences, the loop closes, and it contains a mark."""
    path = prefix + loop
    state = aut.initial
    for src, e in path:
        if src != state or e not in aut.edges[src]:
            return False
        state = e.target
    entry = prefix[-1][1].target if prefix else aut.initial
    return bool(loop) and state == entry and any(0 in e.marks for _, e in loop)


rng = random.Random(7)
shorter = 0
for i in range(3000):
    aut = random_automaton(rng)
    result, _ = shortest_lasso(aut)
    expected = brute_force(aut)
    if expected is None:
        assert result is None, f"automaton {i}: BFS found a lasso, brute force none"
        continue
    assert result is not None, f"automaton {i}: BFS found none, brute force {expected}"
    prefix, loop = result
    assert is_run(aut, prefix, loop), f"automaton {i}: BFS lasso is not a valid accepting run"
    assert len(prefix) + len(loop) == expected, f"automaton {i}: {len(prefix)+len(loop)} vs {expected}"
    # never longer than the lassos of the other searches
    scc, _ = find_accepting_scc(aut)
    p2, l2 = build_lasso(aut, scc)
    s, _ = find_accepting_state(aut)
    p3, l3 = lasso_from_state(aut, s)
    assert expected <= len(p2) + len(l2) and expected <= len(p3) + len(l3)
    shorter += expected < min(len(p2) + len(l2), len(p3) + len(l3))
print(f"3000 random automata: BFS lasso always valid and optimal "
      f"(strictly shorter than both other searches in {shorter} cases)")